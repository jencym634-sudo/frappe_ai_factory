# -*- coding: utf-8 -*-
"""
AIAppFactory package initializer.
Exposes the public facade and exceptions directly under the subpackage namespace.
"""

from ai_app_factory.ai_app_factory.ai_app_factory import AIAppFactory
from ai_app_factory.ai_app_factory.ai_app_factory_exceptions import (
    AIAppFactoryError,
    AIAppFactoryConfigurationError,
    AIAppFactoryExecutionError,
)

__all__ = [
    "AIAppFactory",
    "AIAppFactoryError",
    "AIAppFactoryConfigurationError",
    "AIAppFactoryExecutionError",
]
