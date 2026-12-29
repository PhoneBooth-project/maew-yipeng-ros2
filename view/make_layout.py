"""Writes view/yipeng.json, the layout for the viewer (Lichtblick; Foxglove reads the same kind of file). python3 view/make_layout.py
Left the town, top right behind the tuk-tuk, below it eight tabs: drive by hand, buttons that send the granny somewhere, what the LiDAR sees, the real map, what she is doing, the stations, the
graph of the nodes. film.json, gate.json, above.json, lidar.json, drone.json: one large picture each; recording.json: for a recording without a running ROS."""
import json
from pathlib import Path
on, off = (lambda **k: dict(visible=True, showOutlines=False, **k)), dict(visible=False)


def three(distance, phi, theta, target, follow, mode='follow-none', **extra):
    """distance in metres, phi: 0 from above, 90 along the ground; theta: which side one looks from."""
    topics = {'/city/ground': on(), '/city/houses': on(), '/city/lights': on(), '/city/lanterns': on(), '/city/places': on(), '/traffic/bodies': on(), '/traffic/boxes': off, '/tuktuk/box': off, '/robot_description': off, '/tuktuk/body': on(), '/stations/marks': on(), '/web/players': on(),
              '/guide/path': on(type='line', lineWidth=.35, gradient=['#ffd36bff', '#ff9d3bff']), '/tuktuk/scan': off, '/scan': off, '/map': off, '/goal_pose': off, '/clicked_point': off, '/lidar/points': off, '/lidar/map': off, '/drone/body': on(), '/drone/points': off, '/drone/map': off}
    topics.update(extra)
    return dict(cameraState=dict(perspective=True, distance=distance, phi=phi, thetaOffset=theta, targetOffset=target, target=[0, 0, 0], targetOrientation=[0, 0, 0, 1], fovy=45, near=.3, far=9000),
                followTf=follow, followMode=mode, topics=topics, layers={}, imageMode={}, transforms={},
                scene=dict(backgroundColor='#0b1026', enableStats=False, labelScaleFactor=1, ignoreColladaUpAxis=False, syncCamera=False, transforms=dict(showLabel=False, axisScale=0, lineWidth=0, editable=False, enablePreloading=False)),
                publish=dict(type='pose', poseTopic='/goal_pose', pointTopic='/clicked_point', poseEstimateTopic='/initialpose', poseEstimateXDeviation=.5, poseEstimateYDeviation=.5, poseEstimateThetaDeviation=.26))


NAMELESS = {'/city/places': off, '/stations/marks': off}
points = lambda size, **k: on(pointSize=size, pointShape='circle', **{**dict(colorMode='colormap', colorField='z', colorMap='turbo', minValue=-2.2, maxValue=9.), **k})
# What the LiDAR sees: nothing of the town but its own points; those of this moment are white, what it remembers is coloured by height
SEEN = {**NAMELESS, '/city/houses': off, '/city/ground': off, '/city/lanterns': off, '/lidar/map': points(2.2, minValue=0, maxValue=11.), '/lidar/points': points(2.4, colorMode='flat', flatColor='#ffffffcc')}
TO = dict(thaphae='ประตูท่าแพ', somphet='ตลาดสมเพชร', threekings='สามกษัตริย์', chediluang='วัดเจดีย์หลวง', phrasingh='วัดพระสิงห์', chiangmaigate='ประตูเชียงใหม่', changphueak='ประตูช้างเผือก', siphum='แจ่งศรีภูมิ')
button = lambda id, text, color, topic='/guide/go': dict(topicName=topic, datatype='std_msgs/msg/String', buttonText=text, buttonTooltip=topic, buttonColor=color, advancedView=False, value=json.dumps(dict(data=id)))
line = lambda value, label: dict(value=value, enabled=True, timestampMethod='receiveTime', label=label)
plot = lambda title, low, high, *paths: dict(title=title, paths=[line(*p) for p in paths], minYValue=low, maxYValue=high, showXAxisLabels=True, showYAxisLabels=True, showLegend=True, legendDisplay='floating', showPlotValuesInLegend=False, isSynced=True, xAxisVal='timestamp', sidebarDimension=240, followingViewWidth=60)
FROM_ABOVE = {**NAMELESS, '/city/houses': off, '/city/ground': off, '/city/lanterns': off, '/city/lights': off, '/drone/map': points(2.4, minValue=0, maxValue=14.), '/drone/points': points(3., colorMode='flat', flatColor='#ffffffee')}
BARE = {**NAMELESS, '/city/houses': off, '/city/ground': off, '/city/lanterns': off, '/city/lights': off, '/guide/path': off}
way = lambda colour, w=1.6: on(type='line', lineWidth=w, gradient=[colour, colour])
DRAWN = {**BARE, '/slam/map': on(), '/judge/truth': way('#28e676ff'), '/judge/believed': way('#ff9d3bff'), '/judge/wheels': way('#ff3022ff')}
PLANNED = {**BARE, '/nav/map': on(), '/local_costmap/costmap': on(colorMode='costmap', alpha=.6), '/plan': way('#28e676ff', .35), '/transformed_global_plan': way('#ff9d3bff', .45), '/route_graph': on(), '/scan': points(5., colorMode='flat', flatColor='#ff3022ff')}
ERROR = plot('ห่างจากของจริงกี่เมตร', 0, None, ('/judge/error.data', 'metres'))
PANELS = {
    '3D!drone': three(520, 46, 90, [0, 0, -60], 'drone', 'follow-position', **FROM_ABOVE), 'RawMessages!drone': dict(topicPath='/drone/state.data', diffEnabled=False, diffMethod='custom', diffTopicPath='', showFullMessageForDiff=False, expansion='all'),
    **{f'Publish!d{i}': button(i, t, c, '/drone/go') for i, t, c in (('scan', 'สแกนทั้งเมือง', '#2f6fb4'), ('follow', 'บินตามยาย', '#1f7a4d'), ('home', 'กลับบ้าน', '#c8322b'))},
    '3D!town': three(330, 50, 62, [735, -60, 0], 'map'),
    '3D!ride': three(15, 66, 90, [0, 0, 1.2], 'base_link', 'follow-pose', **NAMELESS, **{'/lidar/points': points(2.2)}),
    '3D!lidar': three(62, 58, 90, [6, 0, 0], 'base_link', 'follow-pose', **SEEN),
    'Teleop!hand': dict(topic='/cmd_vel', publishRate=10, upButton=dict(field='linear-x', value=5), downButton=dict(field='linear-x', value=-2), leftButton=dict(field='angular-z', value=.9), rightButton=dict(field='angular-z', value=-.9)),
    'Gauge!speed': dict(path='/odom.twist.twist.linear.x', minValue=0, maxValue=12, colorMap='turbo', colorMode='colormap', gradient=['#0000ff', '#ff00ff'], reverse=False),
    'Indicator!touch': dict(path='/tuktuk/contacts.data', style='background', fallbackColor='#4a5064', fallbackLabel='รอข้อมูล', rules=[dict(operator='=', rawValue='0', color='#1f7a4d', label='ยังไม่แตะอะไรเลย'), dict(operator='>', rawValue='0', color='#c8322b', label='แตะโดนอะไรไปแล้ว')]),
    'Indicator!mode': dict(path='/guide/mode.data', style='bulb', fallbackColor='#8a8fa3', fallbackLabel='รอคำสั่ง', rules=[dict(operator='=', rawValue=w, color=c, label=t) for w, c, t in (
        ('driving', '#28e676', 'กำลังขับ'), ('light', '#ff3022', 'รอไฟแดง'), ('giving way', '#ffb228', 'ให้ทางรถอื่น'), ('behind', '#ffb228', 'ตามรถคันหน้า'), ('blocked', '#ff3022', 'มีของขวางทาง'), ('arrived', '#45a5ff', 'ถึงแล้วจ้ะ'))]),
    'RawMessages!guide': dict(topicPath='/guide/state.data', diffEnabled=False, diffMethod='custom', diffTopicPath='', showFullMessageForDiff=False, expansion='all'),
    'Plot!speed': plot('ความเร็ว (m/s) กับที่ว่างรอบตัวรถ (m)', -2, 12, ('/odom.twist.twist.linear.x', 'speed'), ('/tuktuk/clearance.data', 'room')),
    'StateTransitions!mode': dict(isSynced=True, showPoints=False, paths=[dict(value='/guide/mode.data', label='ยายกำลังทำอะไร', timestampMethod='receiveTime')], xAxisRange=120),
    'map!real': dict(customTileUrl='', disabledTopics=[], followTopic='/tuktuk/fix', layer='map', topicColors={'/tuktuk/fix': '#2f6fb4'}, zoomLevel=17, center=dict(lat=18.7878, lon=98.9934)),
    'Plot!dust': plot('ฝุ่นและน้ำ: ค่าจำลองทั้งหมด (simulated)', None, None, ('/stations/dust_oldtown/reading.value', 'PM2.5 old town'), ('/stations/dust_cmugate/reading.value', 'PM2.5 CMU gate'), ('/stations/flood_mengrai/reading.value', 'water Mengrai bridge (m)')),
    'TopicGraph!ros': {},
    **{f'Publish!{i}': button(i, t, '#2f6fb4') for i, t in TO.items()}, 'Publish!tour': button('tour', 'พาเที่ยววนรอบเมือง', '#1f7a4d'), 'Publish!stop': button('stop', 'จอดก่อน', '#c8322b'),
}
row, column = (lambda a, b, p: dict(direction='row', first=a, second=b, splitPercentage=p)), (lambda a, b, p: dict(direction='column', first=a, second=b, splitPercentage=p))
pack = lambda layout, panels: dict(configById=panels, globalVariables={}, userNodes={}, playbackConfig=dict(speed=1), layout=layout)
go = lambda *ids: [f'Publish!{i}' for i in ids]
def grid(ids, make=None):
    """Panels in an even row or column."""
    return ids[0] if len(ids) == 1 else make(ids[0], grid(ids[1:], make), 100 / len(ids))
TABS = [('ขับ', row('Teleop!hand', column(row('Gauge!speed', 'Indicator!touch', 50), 'Plot!speed', 45), 38)),
        ('ไปไหนดี', column(grid([grid(go('thaphae', 'somphet', 'threekings', 'chediluang'), row), grid(go('phrasingh', 'chiangmaigate', 'changphueak', 'siphum'), row), grid(go('tour', 'stop'), row)], column), row('Indicator!mode', 'RawMessages!guide', 34), 68)),
        ('LiDAR', '3D!lidar'), ('โดรน', row('3D!drone', column(column('Publish!dscan', 'Publish!dfollow', 50), column('Publish!dhome', 'RawMessages!drone', 50), 50), 76)), ('แผนที่จริง', 'map!real'), ('ยายทำอะไรอยู่', column('StateTransitions!mode', 'Plot!speed', 45)), ('สถานี', 'Plot!dust'), ('ข้างใน ROS', 'TopicGraph!ros')]
PANELS['Tab!more'] = dict(activeTabIdx=0, tabs=[dict(title=t, layout=l) for t, l in TABS])
LAYOUTS = {
    'yipeng': pack(row('3D!town', column('3D!ride', 'Tab!more', 56), 54), PANELS),
    'film': pack('3D!film', {'3D!film': three(17, 68, 84, [1.5, 0, 1.2], 'base_link', 'follow-pose', **NAMELESS, **{'/scan': off})}),
    'gate': pack('3D!gate', {'3D!gate': three(58, 62, 118, [779, -59.5, 2], 'map', **NAMELESS, **{'/scan': off})}),
    # for a recording: boxes, because the models come from the running ROS
    'recording': pack(row('3D!town', '3D!ride', 56), {'3D!town': three(330, 50, 62, [735, -60, 0], 'map', **{'/traffic/boxes': on(), '/tuktuk/box': on(), '/traffic/bodies': off, '/tuktuk/body': off}),
                                                      '3D!ride': three(19, 62, 90, [0, 0, 1.2], 'base_link', 'follow-pose', **NAMELESS, **{'/traffic/boxes': on(), '/tuktuk/box': on(), '/traffic/bodies': off, '/tuktuk/body': off})}),
    'lidar': pack('3D!lidar', {'3D!lidar': three(95, 52, 90, [8, 0, 0], 'base_link', 'follow-pose', **SEEN)}),
    'drone': pack('3D!drone', {'3D!drone': three(1500, 42, 90, [0, 0, 0], 'map', **FROM_ABOVE)}),
    # volume 2: what it draws itself, and what the judge knows. Green: the truth; orange: where it believes it is; red: what the wheels alone would say
    'slam': pack(row('3D!slam', column('3D!near', 'Plot!error', 60), 60), {'3D!slam': three(760, 0, 0, [620, 190, 0], 'map', **DRAWN), '3D!near': three(75, 25, 90, [8, 0, 0], 'base_link', 'follow-pose', **DRAWN, **{'/scan': points(5., colorMode='flat', flatColor='#ff3022ff')}), 'Plot!error': ERROR}),
    'slambig': pack('3D!slam', {'3D!slam': three(760, 0, 0, [620, 190, 0], 'map', **DRAWN)}),
    'nav': pack(row('3D!nav', column('3D!ride', 'Plot!error', 60), 60), {'3D!nav': three(60, 30, 90, [6, 0, 0], 'base_link', 'follow-pose', **PLANNED), '3D!ride': three(17, 66, 90, [1.5, 0, 1.2], 'base_link', 'follow-pose', **NAMELESS, **{'/plan': way('#28e676ff', .3), '/transformed_global_plan': way('#ff9d3bff', .35)}), 'Plot!error': ERROR}),
    'navride': pack('3D!navride', {'3D!navride': three(19, 63, 74, [3, 0, 1.2], 'base_link', 'follow-pose', **NAMELESS, **{'/guide/path': off, '/scan': points(4., colorMode='flat', flatColor='#ff3022ff'), '/plan': way('#28e676ff', .3), '/transformed_global_plan': way('#ff9d3bff', .35)})}),
    'costs': pack('3D!costs', {'3D!costs': three(75, 0, 90, [8, 0, 0], 'base_link', 'follow-pose', **{**PLANNED, '/nav/map': off, '/route_graph': off, '/global_costmap/costmap': on(colorMode='costmap')})}),
    'navbig': pack('3D!nav', {'3D!nav': three(60, 30, 90, [6, 0, 0], 'base_link', 'follow-pose', **PLANNED)}),
    'above': pack('3D!above', {'3D!above': three(330, 50, 62, [735, -60, 0], 'map')}),
}
if __name__ == '__main__':
    for name, layout in LAYOUTS.items(): Path(__file__).with_name(name + '.json').write_text(json.dumps(layout, indent=1) + '\n')
