// replay BAG OUT [STATIC_TF_FILE] --ros-args --params-file ...: feed a bag to the node's callbacks in
// recorded order, in process, so nothing depends on timing. One JSON line per graded scan.
#include <fstream>
#include <iomanip>
#include <sstream>
#include <rosbag2_cpp/readers/sequential_reader.hpp>
#include <rosbag2_cpp/reader.hpp>
#include <tf2_msgs/msg/tf_message.hpp>
#include "rf2o_laser_odometry/CLaserOdometry2DNode.hpp"
static std::ofstream out;
void on_quality(rf2o::CLaserOdometry2DNode & n, const diagnostic_msgs::msg::DiagnosticStatus & st)
{
  auto v = [&](const char * k) {for (auto & e : st.values) {if (e.key == k) {return e.value;}} return std::string("nan");};
  auto num = [&](const char * k) {auto s = v(k); return s.find("nan") != s.npos || s.find("inf") != s.npos ? std::string("null") : s;};
  const auto & p = n.rf2o_ref.robot_pose_;
  const auto & o = n.odom_prior_increment.translation();
  out << std::setprecision(15) << "[" << n.rf2o_ref.current_scan_time.seconds() << ",\"" << st.message << "\",\"" << v("increment")
      << "\"," << num("speed_mps") << "," << num("valid_fraction") << "," << num("sigma_max_m") << "," << num("scan_gap_periods")
      << "," << p.translation()(0) << "," << p.translation()(1) << "," << rf2o::getYaw(p.rotation())
      << "," << (n.has_odom_prior ? 1 : 0) << "," << o(0) << "," << o(1) << "]\n";
}
template<class M> std::shared_ptr<M> de(const rosbag2_storage::SerializedBagMessage & b)
{
  auto m = std::make_shared<M>(); rclcpp::SerializedMessage s(*b.serialized_data);
  rclcpp::Serialization<M>().deserialize_message(&s, m.get()); return m;
}
int main(int argc, char ** argv)
{
  auto a = rclcpp::init_and_remove_ros_arguments(argc, argv);
  auto n = std::make_shared<rf2o::CLaserOdometry2DNode>();
  if (a.size() > 3) {
    std::ifstream f(a[3]); geometry_msgs::msg::TransformStamped t; auto & x = t.transform;
    while (f >> t.header.frame_id >> t.child_frame_id >> x.translation.x >> x.translation.y >> x.translation.z >>
      x.rotation.x >> x.rotation.y >> x.rotation.z >> x.rotation.w) {n->buffer_->setTransform(t, "file", true);}
  }
  out.open(a[2]);
  rosbag2_cpp::Reader r; rosbag2_storage::StorageOptions so; so.uri = a[1]; so.storage_id = "mcap"; r.open(so);
  size_t scans = 0;
  while (r.has_next()) {
    auto b = r.read_next(); const auto & t = b->topic_name;
    if (t == "/scan") {
      auto m = de<sensor_msgs::msg::LaserScan>(*b); ++scans;
      if (getenv("RESAMPLE") && !m->ranges.empty()) {  // nearest beam on a fixed 720-beam grid
        auto o = std::make_shared<sensor_msgs::msg::LaserScan>(*m);
        o->angle_min = -M_PI; o->angle_max = M_PI; o->angle_increment = 2 * M_PI / 719;
        o->time_increment = m->time_increment * m->ranges.size() / 720;
        o->ranges.assign(720, std::numeric_limits<float>::infinity()); o->intensities.clear();
        for (int i = 0; i < 720; ++i) {
          const double at = -M_PI + i * 2 * M_PI / 719;
          const long k = std::lround((at - m->angle_min) / m->angle_increment);
          if (k >= 0 && k < static_cast<long>(m->ranges.size())) {o->ranges[i] = m->ranges[k];}
        }
        m = o;
      }
      n->LaserCallBack(m);
    }
    else if (t == "/odom") {auto m = de<nav_msgs::msg::Odometry>(*b); n->initPoseCallBack(m); n->odomPriorCallBack(m);}
    else if (t == "/tf" || t == "/tf_static") {
      const auto m = de<tf2_msgs::msg::TFMessage>(*b);
      for (auto & x : m->transforms) {n->buffer_->setTransform(x, "bag", t == "/tf_static");}
    }
  }
  std::cout << a[1] << " scans " << scans << std::endl;
  rclcpp::shutdown();
}
