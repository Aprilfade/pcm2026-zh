"""内置模块：由现有独立构建器适配而来。"""

DEFAULT_MODULES = ("challenge", "nego")


class UnknownModuleError(KeyError):
    """模块名未注册，区别于工厂内部的配置错误。"""


def registry() -> dict:
    from .challenge import ChallengeModule
    from .config_tweak import ConfigTweakModule
    from .nego import NegoModule
    from .rider_edit import RiderEditModule
    from .rider_radar import RiderRadarModule
    from .skill_assist import SkillAssistModule
    from .training_assist import TrainingAssistModule

    return {
        "challenge": lambda preset=None: ChallengeModule(preset=preset),
        "nego": NegoModule,
        "config_tweak": ConfigTweakModule,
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
    return tuple(registry())
