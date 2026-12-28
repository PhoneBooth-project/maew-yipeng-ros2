# FloodBoy (water level) and DustBoy (PM2.5). simulated is always true here: no value of a real station ever comes in.
std_msgs/Header header     # frame map
string station
string name
string quantity            # water_level or pm2_5
float32 value
string unit                # m or ug/m3
bool simulated
geometry_msgs/Point position
