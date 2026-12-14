from .navigation.streets import REGIONS, streets
from .navigation.planner import TARGETS, plan
from .nyctaxi import topology, START, SLOTS, STEP
from datetime import timedelta
from .registry import strategies


def config(region='grid'):
    positions, edges = topology()
    nodes = {str(k): dict(row=r, col=c, name=f'区域 {k}') for k, (r, c) in positions.items()}
    options = {group: {key: item[0] for key, item in strategies[group].items()}
               for group in ('search', 'forecast')}
    options['forecast']['atfm'] = 'ATFM'
    return dict(defaultRegion=next(iter(REGIONS), 'grid'),
                traffic=dict(name='纽约出租车', firstDay=START.date().isoformat(),
                             lastDay=(START + (SLOTS - 1) * STEP).date().isoformat(),
                             forecastFrom=(START + timedelta(days=1)).date().isoformat(),
                             defaultDay='2014-12-04', defaultTarget='08:30'),
                nodes=nodes, edges=[[str(a), str(b)] for a, b in edges],
                targets=list(TARGETS), options=options, regions=REGIONS,
                streets=None if region == 'grid' else streets(region).map)
