# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the dock display driven only by the active circuit?
from types import SimpleNamespace as N
from unittest import TestCase
from ChargePose import Dock, state, spring, locations

class Charges(TestCase):
    def test_capacity_and_cut(self):
        q={'0:0#1':1.5,'sales':0.}
        f=N(data={'charge':{'0':q}},powered=lambda n:True)
        self.assertEqual(state(f,0,'sales',1),('wait',0.))
        self.assertEqual(state(f,0,'0:0#1',1),('live',.5))
        self.assertEqual(state(f,0,'0:0#0',2),('off',0.))
        self.assertEqual(state(f,0,'sales',2),('live',0.))
        f.powered=lambda n:False
        self.assertEqual(state(f,0,'0:0#1',2),('out',.5))
        self.assertEqual((spring(0),spring(.5),spring(1)),(0.,1.,0.))
    def test_disjoint_stationary_positions_and_release(self):
        d=Dock.__new__(Dock)
        d.xy=(0.,0.)
        f=N(_frames={'0:0':N(n=0)},_network=lambda _:N(blocked=lambda start,end:end[1]<-10.))
        d.slots=locations(f,'0:0',d.xy,0)
        self.assertEqual(len(d.slots),3)
        self.assertTrue(all(y>=-10 for x,y in d.slots))
        d.assigned={}
        d.activity={}
        displayed={d.parking(k,d.xy,True) for k in ('sales','0:0#0','0:0#1')}
        self.assertEqual(len(displayed),3)
        self.assertEqual(d.parking('sales',(80,0),False),(80,0))
        self.assertNotIn('sales',d.assigned)
        self.assertEqual(len(d.assigned),2)

