"""Pinned Morpheus rules for the standalone V080 edition."""
from .opening_scene import PinnedTables


RELEASE = "26-11-27-15-06-12-14016618"
CDN = f"https://ak.hycdn.cn/assetbundle/official/Android/assets/{RELEASE}/"
COMMIT = "9a71210244df6a1db918b9637a43418c4727a5fd"
TABLE_INDEX = "7e2a0fd7dc7964d696dd3e1f7bae97c094398bc75e0926cb254aa21b4bddf1ac"
CATALOG = "90b057306537d43bfbda48d8616a071e04453ca00412c9e63d6110065bb416bb"
TIME_MANAGER = "80f3d6d3d1d3f0b59fd1a879140bfa5ed249952fc0e8f29f071514d90c035f9a"
SNAPSHOT = "runs/2026-12-02-cn2801-gamedata"
PLAYER = "runs/2026-12-02-core-cn2801"


class V080Tables(PinnedTables):
    data_version = "V080"
    script_asset_sha256 = "443eea0ba8e13dc87b123968c81a15f55fe285cf11e20060d281ad2530ceb535"

    def __new__(cls, data_root=None):
        if data_root is not None:
            from tools.package_v080 import V080PackageTables
            return V080PackageTables(data_root)
        return super().__new__(cls)

    def __init__(self, data_root=None):
        super().__init__()
