import unittest

from backend.entities import Node, Road, RoadNetwork, RoutePlanner
from backend.navigation.planner import plan
from backend.service import config


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.places = [Node('X', '家', 0, 0), Node('Y', '桥头', 1, 0), Node('Z', '学校', 2, 0)]
        self.bridge = Road('桥', 'X', 'Y', 1, 100, (80,) * 6)
        lane = Road('小路', 'Y', 'Z', 1, 100, (20,) * 6)
        direct = Road('直达路', 'X', 'Z', 2.4, 100, (10,) * 6)
        self.network = RoadNetwork(self.places, [self.bridge, lane, direct])

    def test_connections(self):
        self.assertIs(self.network.between('Y', 'X'), self.bridge)
        self.assertEqual(self.network.neighbors('桥'), ('小路', '直达路'))
        self.assertEqual(self.bridge.load(80), .8)

    def test_custom_planner(self):
        planner = RoutePlanner(self.network)
        self.assertEqual(planner.plan('X', 'Z', alpha=1)['segments'], ['桥', '小路'])
        self.assertEqual(planner.plan('Z', 'X', alpha=0)['segments'], ['直达路'])
        for row in planner.compare('X', 'Z', alpha=0):
            self.assertEqual(row['replay'], 2.424)
        self.assertEqual(plan()['path'], list('ABCG'))

    def test_invalid_network(self):
        with self.assertRaises(ValueError):
            Road('无容量', 'X', 'Y', 1, 0, (1,) * 6)
        with self.assertRaises(ValueError):
            RoadNetwork(self.places[:1], [self.bridge])
        with self.assertRaises(ValueError):
            RoadNetwork(self.places, [self.bridge, Road('重复', 'Y', 'X', 2, 10, (1,) * 6)])
        short = RoadNetwork(self.places, [Road('桥', 'X', 'Y', 1, 100, (1,))])
        with self.assertRaisesRegex(ValueError, '历史车流'):
            RoutePlanner(short).plan('X', 'Y')

    def test_config_is_a_copy(self):
        config()['roads'][0]['history'].clear()
        self.assertEqual(len(config()['roads'][0]['history']), 6)
