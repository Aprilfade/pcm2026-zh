"""内置模块：由现有独立构建器适配而来。"""

DEFAULT_MODULES = ("challenge", "nego")
# 实验性原生 GUI 页面模块：只允许 --module native_ui 显式启用，不进 all
EXPERIMENTAL_MODULES = ("native_ui",)


class UnknownModuleError(KeyError):
    """模块名未注册，区别于工厂内部的配置错误。"""


def registry() -> dict:
    from .challenge import ChallengeModule
    from .config_tweak import ConfigTweakModule
    from .native_ui import NativeUIModule
    from .nego import NegoModule
    from .rider_edit import RiderEditModule
    from .rider_radar import RiderRadarModule
    from .skill_assist import SkillAssistModule
    from .training_assist import TrainingAssistModule

    return {
        "challenge": lambda preset=None: ChallengeModule(preset=preset),
        "nego": NegoModule,
        "config_tweak": ConfigTweakModule,
        "native_ui": NativeUIModule,
        "skill_assist": SkillAssistModule,
        "training_assist": TrainingAssistModule,
        "rider_radar": RiderRadarModule,
        "rider_edit": RiderEditModule,
    }


def create(name: str, preset: str | None = None):
    factory = registry().get(name)
    if factory is None:
        raise UnknownModuleError(name)
    return factory(preset=preset) if name == "challenge" else factory()


def all_names() -> tuple[str, ...]:
    return tuple(n for n in registry() if n not in EXPERIMENTAL_MODULES)
