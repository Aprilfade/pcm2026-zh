"""超级 Mod 融合框架：单一 PCM.cxe 载体 + 模块注册表 + 统一资源分配器。"""
from .core import (BuildError, ChkImage, Context, Module, Site, EXPECTED_CHK_SHA256,
                   SUPPORTED_STEAM_BUILDID, DEFAULT_PAK, DEFAULT_CDKE)

__all__ = ["BuildError", "ChkImage", "Context", "Module", "Site", "EXPECTED_CHK_SHA256",
           "SUPPORTED_STEAM_BUILDID", "DEFAULT_PAK", "DEFAULT_CDKE"]
