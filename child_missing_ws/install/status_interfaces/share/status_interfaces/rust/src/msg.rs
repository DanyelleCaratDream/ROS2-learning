#[cfg(feature = "serde")]
use serde::{Deserialize, Serialize};



// Corresponds to status_interfaces__msg__SystemStatus

// This struct is not documented.
#[allow(missing_docs)]

#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct SystemStatus {
    /// 显示时间戳
    pub stamp: builtin_interfaces::msg::Time,

    /// 名字
    pub name: std::string::String,

    /// 团队名字
    pub teamname: std::string::String,

    /// 生日
    pub birthday: std::string::String,

    /// 星座
    pub star_sign: std::string::String,

    /// 句子
    pub sen: std::string::String,

}



impl Default for SystemStatus {
  fn default() -> Self {
    <Self as rosidl_runtime_rs::Message>::from_rmw_message(super::msg::rmw::SystemStatus::default())
  }
}

impl rosidl_runtime_rs::Message for SystemStatus {
  type RmwMsg = super::msg::rmw::SystemStatus;

  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> {
    match msg_cow {
      std::borrow::Cow::Owned(msg) => std::borrow::Cow::Owned(Self::RmwMsg {
        stamp: builtin_interfaces::msg::Time::into_rmw_message(std::borrow::Cow::Owned(msg.stamp)).into_owned(),
        name: msg.name.as_str().into(),
        teamname: msg.teamname.as_str().into(),
        birthday: msg.birthday.as_str().into(),
        star_sign: msg.star_sign.as_str().into(),
        sen: msg.sen.as_str().into(),
      }),
      std::borrow::Cow::Borrowed(msg) => std::borrow::Cow::Owned(Self::RmwMsg {
        stamp: builtin_interfaces::msg::Time::into_rmw_message(std::borrow::Cow::Borrowed(&msg.stamp)).into_owned(),
        name: msg.name.as_str().into(),
        teamname: msg.teamname.as_str().into(),
        birthday: msg.birthday.as_str().into(),
        star_sign: msg.star_sign.as_str().into(),
        sen: msg.sen.as_str().into(),
      })
    }
  }

  fn from_rmw_message(msg: Self::RmwMsg) -> Self {
    Self {
      stamp: builtin_interfaces::msg::Time::from_rmw_message(msg.stamp),
      name: msg.name.to_string(),
      teamname: msg.teamname.to_string(),
      birthday: msg.birthday.to_string(),
      star_sign: msg.star_sign.to_string(),
      sen: msg.sen.to_string(),
    }
  }
}


