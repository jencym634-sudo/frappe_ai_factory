# -*- coding: utf-8 -*-
"""
Serialization module for the Model Layer.
Provides a generic ModelSerializer to convert dataclasses to and from 
dictionaries and JSON strings, supporting nested dataclasses, Lists, and Unions.
"""

import json
from dataclasses import asdict, fields, is_dataclass
from typing import Any, Dict, List, Type, TypeVar, Union, get_args, get_origin

T = TypeVar('T')


class ModelSerializer:
    """
    Extensible and generic serializer for dataclasses.
    Supports nested dataclasses, generic Lists, and Optional/Union types.
    """

    @staticmethod
    def to_dict(instance: Any) -> Dict[str, Any]:
        """
        Serializes any dataclass instance to a dictionary recursively.
        
        Args:
            instance: A dataclass instance.
            
        Returns:
            Dict[str, Any]: The serialized dictionary representation.
            
        Raises:
            TypeError: If the instance is not a dataclass.
        """
        if not is_dataclass(instance):
            raise TypeError(f"Object of type {type(instance)} is not a dataclass.")
        return asdict(instance)

    @classmethod
    def from_dict(cls, cls_type: Type[T], data: Dict[str, Any]) -> T:
        """
        Deserializes a dictionary into a dataclass instance recursively.
        
        Args:
            cls_type (Type[T]): The target dataclass type.
            data (Dict[str, Any]): The dictionary containing data.
            
        Returns:
            T: A populated instance of cls_type.
            
        Raises:
            TypeError: If cls_type is not a dataclass.
        """
        if not is_dataclass(cls_type):
            raise TypeError(f"Target type {cls_type} is not a dataclass.")

        if data is None:
            return None  # type: ignore

        init_kwargs = {}
        for f in fields(cls_type):
            if not f.init:
                continue

            field_name = f.name
            if field_name not in data:
                continue

            val = data[field_name]
            field_type = f.type

            init_kwargs[field_name] = cls._deserialize_value(field_type, val)

        return cls_type(**init_kwargs)

    @classmethod
    def to_json(cls, instance: Any, indent: int = None) -> str:
        """
        Serializes a dataclass instance to a JSON string.
        
        Args:
            instance: A dataclass instance.
            indent (int, optional): Indentation level for pretty-printing.
            
        Returns:
            str: JSON string representation.
        """
        dict_data = cls.to_dict(instance)
        return json.dumps(dict_data, indent=indent)

    @classmethod
    def from_json(cls, cls_type: Type[T], json_str: str) -> T:
        """
        Deserializes a JSON string into a dataclass instance.
        
        Args:
            cls_type (Type[T]): The target dataclass type.
            json_str (str): The JSON string data.
            
        Returns:
            T: A populated instance of cls_type.
        """
        data = json.loads(json_str)
        return cls.from_dict(cls_type, data)

    @classmethod
    def _deserialize_value(cls, field_type: Any, val: Any) -> Any:
        """
        Recursively deserializes a single field value based on its type hint.
        """
        if is_dataclass(field_type):
            if isinstance(val, dict):
                return cls.from_dict(field_type, val)
            return val

        origin = get_origin(field_type)
        args = get_args(field_type)

        if origin is list or origin is List:
            if args and is_dataclass(args[0]):
                sub_type = args[0]
                if val is not None and isinstance(val, list):
                    return [cls.from_dict(sub_type, item) for item in val if isinstance(item, dict)]
            return val

        if origin is Union:
            # Handle Optional / Union types by extracting the first non-None dataclass type
            non_none_args = [arg for arg in args if arg is not type(None)]
            if non_none_args:
                target_arg = non_none_args[0]
                if is_dataclass(target_arg) and isinstance(val, dict):
                    return cls.from_dict(target_arg, val)

        return val
