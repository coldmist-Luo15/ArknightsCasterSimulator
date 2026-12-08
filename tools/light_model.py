"""Portable binary classifiers and regressors with standard-library inference."""
from importlib.util import find_spec
from math import exp, isfinite, log, sqrt
from statistics import fmean


def sigmoid(x):
    return 1/(1+exp(-x)) if x >= 0 else (p := exp(x))/(1+p)


def regression_band(progress, prediction, width):
    time_bin = max(0, min(9, int(progress*10)))
    return time_bin, f"{time_bin}/{int(max(0., prediction)/width)}"


def fit(names, vectors, labels, backend="auto", *, epochs=180):
    if not vectors or len(vectors) != len(labels) or any(len(v) != len(names) or
            any(not isfinite(x) for x in v) for v in vectors) or any(y not in (0, 1) for y in labels):
        raise ValueError("训练样本为空或特征、标签无效")
    if backend == "auto":
        backend = next((b for b in ("lightgbm", "sklearn", "numpy") if find_spec(b)), "python")
    header = dict(format=1, features=list(names))
    n = len(labels)
    bias = log((sum(labels)+.5)/(n-sum(labels)+.5))
    if min(labels) == max(labels):
        return dict(header, backend="constant", bias=bias)
    if backend == "lightgbm":
        import lightgbm as lgb
        import numpy as np
        data = lgb.Dataset(np.asarray(vectors, dtype=float), label=labels, feature_name=list(names))
        booster = lgb.train(dict(objective="binary", verbosity=-1, num_leaves=8, min_data_in_leaf=2,
                                 num_threads=1, deterministic=True, force_col_wise=True), data, num_boost_round=50)
        return dict(header, backend=backend, trees=[t["tree_structure"] for t in booster.dump_model()["tree_info"]])
    center = [fmean(c) for c in zip(*vectors)]
    scale = [sqrt(fmean((x-m)**2 for x in c)) or 1. for m, c in zip(center, zip(*vectors))]
    xs = [[(x-m)/s for x, m, s in zip(v, center, scale)] for v in vectors]
    weights = [0.] * len(names)
    if backend == "sklearn":
        from sklearn.linear_model import LogisticRegression
        model = LogisticRegression(C=1/(.01*n), max_iter=epochs, random_state=0).fit(xs, labels)
        weights, bias = model.coef_[0].tolist(), float(model.intercept_[0])
    elif backend == "numpy":
        import numpy as np
        x, y, w = np.asarray(xs), np.asarray(labels), np.asarray(weights)
        for _ in range(epochs):
            error = 1/(1+np.exp(-np.clip(x@w+bias, -500, 500))) - y
            w -= .2 * (x.T@error/n + .01*w)
            bias -= .2 * float(error.mean())
        weights = w.tolist()
    elif backend == "python":
        for _ in range(epochs):
            err = [sigmoid(bias + sum(w*x for w, x in zip(weights, row)))-y for row, y in zip(xs, labels)]
            for i, w in enumerate(weights):
                weights[i] -= .2*(sum(e*r[i] for e, r in zip(err, xs))/n + .01*w)
            bias -= .2*fmean(err)
    else:
        raise ValueError("未知模型后端")
    return dict(header, backend=backend, weights=weights, center=center, scale=scale, bias=bias)


def fit_regression(names, vectors, targets, backend="auto", *, ridge=.01):
    if (not vectors or len(vectors) != len(targets) or not all(isfinite(y) for y in targets)
            or any(len(v) != len(names) or not all(map(isfinite, v)) for v in vectors)):
        raise ValueError("回归样本为空或特征、目标无效")
    if backend == "auto":
        backend = "python"
        if find_spec("lightgbm"):
            try:
                import lightgbm
                import numpy
            except (ImportError, OSError):
                pass
            else:
                backend = "lightgbm"
    header = dict(format=2, objective="regression", features=list(names))
    mean = fmean(targets)
    if min(targets) == max(targets):
        return dict(header, backend="constant", bias=mean)
    if backend == "lightgbm":
        import lightgbm as lgb
        import numpy as np
        data = lgb.Dataset(np.asarray(vectors, dtype=float), label=targets, feature_name=list(names))
        booster = lgb.train(dict(objective="regression", verbosity=-1, num_leaves=8, min_data_in_leaf=2,
                                 num_threads=1, deterministic=True, force_col_wise=True), data, num_boost_round=50)
        return dict(header, backend=backend, trees=[t["tree_structure"] for t in booster.dump_model()["tree_info"]])
    columns = list(zip(*vectors))
    center = [fmean(c) for c in columns]
    scale = [sqrt(fmean((v-m)**2 for v in c)) or 1. for c, m in zip(columns, center)]
    xs = [[(v-m)/s for v in c] for c, m, s in zip(columns, center, scale)]
    y = [v-mean for v in targets]
    # Solve (X'X/n + ridge I) w = X'y/n. Ridge makes the system positive definite.
    size = len(xs)
    matrix = [[fmean(a*b for a,b in zip(c,d)) + (ridge if i == j else 0)
               for j,d in enumerate(xs)] for i,c in enumerate(xs)]
    rhs = [fmean(a*b for a,b in zip(c,y)) for c in xs]
    if backend == "numpy":
        import numpy as np
        weights = np.linalg.solve(matrix, rhs).tolist()
    elif backend == "sklearn":
        from sklearn.linear_model import Ridge
        weights = Ridge(alpha=ridge*len(y), fit_intercept=False).fit(list(zip(*xs)), y).coef_.tolist()
    elif backend == "python":
        for i in range(size):
            for j in range(i+1, size):
                factor = matrix[j][i]/matrix[i][i]
                for k in range(i+1, size):
                    matrix[j][k] -= factor*matrix[i][k]
                rhs[j] -= factor*rhs[i]
        weights = [0.]*size
        for i in reversed(range(size)):
            weights[i] = (rhs[i]-sum(matrix[i][j]*weights[j] for j in range(i+1, size)))/matrix[i][i]
    else:
        raise ValueError("未知回归后端")
    return dict(header, backend=backend, bias=mean, weights=weights, center=center, scale=scale, ridge=ridge)


def score(model, row, *, explain=False):
    if len(row) != len(model["features"]):
        raise ValueError("预测特征维数不匹配")
    contributions = [0.] * len(row)
    total = model.get("bias", 0.)
    if model["backend"] == "lightgbm":
        for node in model["trees"]:
            while "split_feature" in node:
                i = node["split_feature"]
                child = node["left_child" if row[i] <= node["threshold"] else "right_child"]
                contributions[i] += child.get("leaf_value", child.get("internal_value", 0.))-node["internal_value"]
                node = child
            total += node["leaf_value"]
    elif model["backend"] != "constant":
        contributions = [w*(x-m)/s for w, x, m, s in zip(model["weights"], row, model["center"], model["scale"], strict=True)]
        total += sum(contributions)
    prediction = total if model.get("objective") == "regression" else sigmoid(total)
    return (prediction, contributions) if explain else prediction
