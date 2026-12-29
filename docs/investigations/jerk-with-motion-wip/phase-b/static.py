import sys, rosbag2_py
from rclpy.serialization import deserialize_message
from tf2_msgs.msg import TFMessage
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=sys.argv[1], storage_id='mcap'), rosbag2_py.ConverterOptions('cdr', 'cdr'))
while r.has_next():
    t, d, _ = r.read_next()
    if t == '/tf_static':
        for x in deserialize_message(d, TFMessage).transforms:
            v, q = x.transform.translation, x.transform.rotation
            print(x.header.frame_id, x.child_frame_id, v.x, v.y, v.z, q.x, q.y, q.z, q.w)
