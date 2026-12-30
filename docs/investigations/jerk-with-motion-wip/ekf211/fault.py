import sys
p=sys.argv[1]+'/src/passthrough_odom_publisher.cpp'; s=open(p).read()
a='''          navigation->header.stamp = rclcpp::Time(navigation->header.stamp) + stamp_offset;
          pub_->publish(*navigation);'''
assert s.count(a)==1
s=s.replace(a,'''          navigation->header.stamp = rclcpp::Time(navigation->header.stamp) + stamp_offset;
          // TEST ONLY fault injection, never committed. Unset variables change nothing.
          const auto fault = [](const char * n) {const char * v = std::getenv(n); return v ? std::atof(v) : 0.0;};
          static const double f_off = fault("FAULT_OFFSET"), f_yaw = fault("FAULT_YAW_DEG") * M_PI / 180, f_none = fault("FAULT_NO_SCAN");
          RCLCPP_INFO_ONCE(get_logger(), "FAULT offset=%.3f yaw=%.4f no_scan=%.0f", f_off, f_yaw, f_none);
          if (f_none > 0) return;
          if (f_off != 0 || f_yaw != 0) {
            static const double x0 = navigation->pose.pose.position.x, y0 = navigation->pose.pose.position.y;
            auto & q = navigation->pose.pose.position; const double dx = q.x - x0, dy = q.y - y0;
            q.x = x0 + std::cos(f_yaw) * dx - std::sin(f_yaw) * dy + f_off;
            q.y = y0 + std::sin(f_yaw) * dx + std::cos(f_yaw) * dy;
          }
          pub_->publish(*navigation);''')
s='#include <cmath>\n#include <cstdlib>\n'+s; open(p,'w').write(s)
