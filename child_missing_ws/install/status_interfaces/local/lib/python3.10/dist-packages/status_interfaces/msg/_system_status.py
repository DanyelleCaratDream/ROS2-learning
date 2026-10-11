# generated from rosidl_generator_py/resource/_idl.py.em
# with input from status_interfaces:msg/SystemStatus.idl
# generated code does not contain a copyright notice


# Import statements for member types

import builtins  # noqa: E402, I100

import rosidl_parser.definition  # noqa: E402, I100


class Metaclass_SystemStatus(type):
    """Metaclass of message 'SystemStatus'."""

    _CREATE_ROS_MESSAGE = None
    _CONVERT_FROM_PY = None
    _CONVERT_TO_PY = None
    _DESTROY_ROS_MESSAGE = None
    _TYPE_SUPPORT = None

    __constants = {
    }

    @classmethod
    def __import_type_support__(cls):
        try:
            from rosidl_generator_py import import_type_support
            module = import_type_support('status_interfaces')
        except ImportError:
            import logging
            import traceback
            logger = logging.getLogger(
                'status_interfaces.msg.SystemStatus')
            logger.debug(
                'Failed to import needed modules for type support:\n' +
                traceback.format_exc())
        else:
            cls._CREATE_ROS_MESSAGE = module.create_ros_message_msg__msg__system_status
            cls._CONVERT_FROM_PY = module.convert_from_py_msg__msg__system_status
            cls._CONVERT_TO_PY = module.convert_to_py_msg__msg__system_status
            cls._TYPE_SUPPORT = module.type_support_msg__msg__system_status
            cls._DESTROY_ROS_MESSAGE = module.destroy_ros_message_msg__msg__system_status

            from builtin_interfaces.msg import Time
            if Time.__class__._TYPE_SUPPORT is None:
                Time.__class__.__import_type_support__()

    @classmethod
    def __prepare__(cls, name, bases, **kwargs):
        # list constant names here so that they appear in the help text of
        # the message class under "Data and other attributes defined here:"
        # as well as populate each message instance
        return {
        }


class SystemStatus(metaclass=Metaclass_SystemStatus):
    """Message class 'SystemStatus'."""

    __slots__ = [
        '_stamp',
        '_name',
        '_teamname',
        '_birthday',
        '_star_sign',
        '_sen',
    ]

    _fields_and_field_types = {
        'stamp': 'builtin_interfaces/Time',
        'name': 'string',
        'teamname': 'string',
        'birthday': 'string',
        'star_sign': 'string',
        'sen': 'string',
    }

    SLOT_TYPES = (
        rosidl_parser.definition.NamespacedType(['builtin_interfaces', 'msg'], 'Time'),  # noqa: E501
        rosidl_parser.definition.UnboundedString(),  # noqa: E501
        rosidl_parser.definition.UnboundedString(),  # noqa: E501
        rosidl_parser.definition.UnboundedString(),  # noqa: E501
        rosidl_parser.definition.UnboundedString(),  # noqa: E501
        rosidl_parser.definition.UnboundedString(),  # noqa: E501
    )

    def __init__(self, **kwargs):
        assert all('_' + key in self.__slots__ for key in kwargs.keys()), \
            'Invalid arguments passed to constructor: %s' % \
            ', '.join(sorted(k for k in kwargs.keys() if '_' + k not in self.__slots__))
        from builtin_interfaces.msg import Time
        self.stamp = kwargs.get('stamp', Time())
        self.name = kwargs.get('name', str())
        self.teamname = kwargs.get('teamname', str())
        self.birthday = kwargs.get('birthday', str())
        self.star_sign = kwargs.get('star_sign', str())
        self.sen = kwargs.get('sen', str())

    def __repr__(self):
        typename = self.__class__.__module__.split('.')
        typename.pop()
        typename.append(self.__class__.__name__)
        args = []
        for s, t in zip(self.__slots__, self.SLOT_TYPES):
            field = getattr(self, s)
            fieldstr = repr(field)
            # We use Python array type for fields that can be directly stored
            # in them, and "normal" sequences for everything else.  If it is
            # a type that we store in an array, strip off the 'array' portion.
            if (
                isinstance(t, rosidl_parser.definition.AbstractSequence) and
                isinstance(t.value_type, rosidl_parser.definition.BasicType) and
                t.value_type.typename in ['float', 'double', 'int8', 'uint8', 'int16', 'uint16', 'int32', 'uint32', 'int64', 'uint64']
            ):
                if len(field) == 0:
                    fieldstr = '[]'
                else:
                    assert fieldstr.startswith('array(')
                    prefix = "array('X', "
                    suffix = ')'
                    fieldstr = fieldstr[len(prefix):-len(suffix)]
            args.append(s[1:] + '=' + fieldstr)
        return '%s(%s)' % ('.'.join(typename), ', '.join(args))

    def __eq__(self, other):
        if not isinstance(other, self.__class__):
            return False
        if self.stamp != other.stamp:
            return False
        if self.name != other.name:
            return False
        if self.teamname != other.teamname:
            return False
        if self.birthday != other.birthday:
            return False
        if self.star_sign != other.star_sign:
            return False
        if self.sen != other.sen:
            return False
        return True

    @classmethod
    def get_fields_and_field_types(cls):
        from copy import copy
        return copy(cls._fields_and_field_types)

    @builtins.property
    def stamp(self):
        """Message field 'stamp'."""
        return self._stamp

    @stamp.setter
    def stamp(self, value):
        if __debug__:
            from builtin_interfaces.msg import Time
            assert \
                isinstance(value, Time), \
                "The 'stamp' field must be a sub message of type 'Time'"
        self._stamp = value

    @builtins.property
    def name(self):
        """Message field 'name'."""
        return self._name

    @name.setter
    def name(self, value):
        if __debug__:
            assert \
                isinstance(value, str), \
                "The 'name' field must be of type 'str'"
        self._name = value

    @builtins.property
    def teamname(self):
        """Message field 'teamname'."""
        return self._teamname

    @teamname.setter
    def teamname(self, value):
        if __debug__:
            assert \
                isinstance(value, str), \
                "The 'teamname' field must be of type 'str'"
        self._teamname = value

    @builtins.property
    def birthday(self):
        """Message field 'birthday'."""
        return self._birthday

    @birthday.setter
    def birthday(self, value):
        if __debug__:
            assert \
                isinstance(value, str), \
                "The 'birthday' field must be of type 'str'"
        self._birthday = value

    @builtins.property
    def star_sign(self):
        """Message field 'star_sign'."""
        return self._star_sign

    @star_sign.setter
    def star_sign(self, value):
        if __debug__:
            assert \
                isinstance(value, str), \
                "The 'star_sign' field must be of type 'str'"
        self._star_sign = value

    @builtins.property
    def sen(self):
        """Message field 'sen'."""
        return self._sen

    @sen.setter
    def sen(self, value):
        if __debug__:
            assert \
                isinstance(value, str), \
                "The 'sen' field must be of type 'str'"
        self._sen = value
