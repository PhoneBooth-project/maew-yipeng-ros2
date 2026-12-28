# One vehicle in the streets, whoever moves it: the traffic of ROS, the tuk-tuk of ยายสาย, a player of the web game.
string SOURCE_TRAFFIC=traffic
string SOURCE_TUKTUK=tuktuk
string SOURCE_WEB=web
string source
uint32 id                  # the same as long as the vehicle exists; unique within its source
string kind                # tuktuk, scooter, songthaew, car, bus, truck
geometry_msgs/Pose pose    # in header.frame_id of the array: on the ground, in the middle of the vehicle, x ahead
float32 speed              # m/s ahead, negative: backwards
geometry_msgs/Vector3 size # x long, y wide, z high, metres
std_msgs/ColorRGBA paint
string name                # of a player, else empty
