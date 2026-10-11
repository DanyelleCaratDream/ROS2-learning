// generated from rosidl_generator_cpp/resource/idl__builder.hpp.em
// with input from status_interfaces:msg/SystemStatus.idl
// generated code does not contain a copyright notice

#ifndef STATUS_INTERFACES__MSG__DETAIL__SYSTEM_STATUS__BUILDER_HPP_
#define STATUS_INTERFACES__MSG__DETAIL__SYSTEM_STATUS__BUILDER_HPP_

#include <algorithm>
#include <utility>

#include "status_interfaces/msg/detail/system_status__struct.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


namespace status_interfaces
{

namespace msg
{

namespace builder
{

class Init_SystemStatus_sen
{
public:
  explicit Init_SystemStatus_sen(::status_interfaces::msg::SystemStatus & msg)
  : msg_(msg)
  {}
  ::status_interfaces::msg::SystemStatus sen(::status_interfaces::msg::SystemStatus::_sen_type arg)
  {
    msg_.sen = std::move(arg);
    return std::move(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

class Init_SystemStatus_star_sign
{
public:
  explicit Init_SystemStatus_star_sign(::status_interfaces::msg::SystemStatus & msg)
  : msg_(msg)
  {}
  Init_SystemStatus_sen star_sign(::status_interfaces::msg::SystemStatus::_star_sign_type arg)
  {
    msg_.star_sign = std::move(arg);
    return Init_SystemStatus_sen(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

class Init_SystemStatus_birthday
{
public:
  explicit Init_SystemStatus_birthday(::status_interfaces::msg::SystemStatus & msg)
  : msg_(msg)
  {}
  Init_SystemStatus_star_sign birthday(::status_interfaces::msg::SystemStatus::_birthday_type arg)
  {
    msg_.birthday = std::move(arg);
    return Init_SystemStatus_star_sign(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

class Init_SystemStatus_teamname
{
public:
  explicit Init_SystemStatus_teamname(::status_interfaces::msg::SystemStatus & msg)
  : msg_(msg)
  {}
  Init_SystemStatus_birthday teamname(::status_interfaces::msg::SystemStatus::_teamname_type arg)
  {
    msg_.teamname = std::move(arg);
    return Init_SystemStatus_birthday(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

class Init_SystemStatus_name
{
public:
  explicit Init_SystemStatus_name(::status_interfaces::msg::SystemStatus & msg)
  : msg_(msg)
  {}
  Init_SystemStatus_teamname name(::status_interfaces::msg::SystemStatus::_name_type arg)
  {
    msg_.name = std::move(arg);
    return Init_SystemStatus_teamname(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

class Init_SystemStatus_stamp
{
public:
  Init_SystemStatus_stamp()
  : msg_(::rosidl_runtime_cpp::MessageInitialization::SKIP)
  {}
  Init_SystemStatus_name stamp(::status_interfaces::msg::SystemStatus::_stamp_type arg)
  {
    msg_.stamp = std::move(arg);
    return Init_SystemStatus_name(msg_);
  }

private:
  ::status_interfaces::msg::SystemStatus msg_;
};

}  // namespace builder

}  // namespace msg

template<typename MessageType>
auto build();

template<>
inline
auto build<::status_interfaces::msg::SystemStatus>()
{
  return status_interfaces::msg::builder::Init_SystemStatus_stamp();
}

}  // namespace status_interfaces

#endif  // STATUS_INTERFACES__MSG__DETAIL__SYSTEM_STATUS__BUILDER_HPP_
