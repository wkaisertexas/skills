# ROS

- Check that each ROS package directory name matches the package name declared in `package.xml`.
- Normalize gtest naming to `test_<name>` when the repo wants that convention.
- For files defining `class ... : public rclcpp::Node`, prefer filenames ending in `_node` when the repo uses that pattern.
- Replace unnecessary `this->` prefixes on common `rclcpp::Node` helpers when the change is purely mechanical:
  - `create_subscription`
  - `create_publisher`
  - `get_clock`
  - `create_timer`
  - `get_logger`
  - `declare_parameter`
- Replace `rclcpp::Time(msg.header.stamp).seconds()` style conversions in place of manual `sec + nanosec * 1e-9` arithmetic.
- Replace `get_clock().now()` with `now()` when the surrounding API supports it.
- Replace `.set__field(...)` message builder syntax with direct assignment when the codebase has already standardized on assignment.
- Prefer a CMake toolchain configuration over repeated `--cmake-args` flags when the repo is formalizing build setup.
- Treat ROS-wide naming or CMake changes as higher impact than local mechanical fixes. Scope carefully.
