import unittest
import pandas as pd
import numpy as np
import trackpy_rs as tp

class Linking(unittest.TestCase):
    def test_penalty(self):
        f = pd.DataFrame(dict(x=[0,8,7,15], y=[0,0,8,8], frame=[0,0,1,1]))
        self.assertEqual(tp.link(f,13).particle.tolist(),[0,1,0,1])
        self.assertEqual(tp.link(f,12).particle.tolist(),[0,1,1,2])
        self.assertNotIn("particle",f)

    def test_stable_sort_preserves_input(self):
        points = pd.DataFrame(
            {"frame": [1, 0, 1, 0], "x": [5, 0, 0, 5], "y": [0, 0, 0, 0]},
            index=pd.Index([9, 4, 2, 6], name="frame"),
        )
        original = points.copy()
        tracks = tp.link(points, 1)
        pd.testing.assert_frame_equal(points, original)
        self.assertEqual(tracks.index.tolist(), [4, 6, 9, 2])
        self.assertEqual(tracks.particle.tolist(), [0, 1, 1, 0])

    def test_memory(self):
        a = np.zeros((1,2))
        for gap in range(6):
            for mem in range(5):
                out=list(tp.link_iter([(-4,a),(gap-3,a)],1,memory=mem))
                self.assertEqual(out[-1][1],[int(gap>mem)])

    def test_empty(self):
        a=np.ones((1,3))
        self.assertEqual(list(tp.link_iter([a,a[:0],a],1,memory=1)),[(0,[0]),(1,[]),(2,[0])])
        self.assertEqual(list(tp.link_iter([],1)),[])

    def test_anisotropic(self):
        f=pd.DataFrame(dict(t=[3,2,4],u=[2,0,2],v=[0,0,2],z=[0,0,0]),index=[7,8,10])
        out=tp.link(f,[3,1,1],["u","v","z"],"t")
        self.assertEqual(out.index.tolist(),[8,7,10])
        self.assertEqual(out.particle.tolist(),[0,0,1])

    def test_invalid(self):
        a=np.ones((2,2))
        for r in [0,-1,np.nan,np.inf]:
            with self.assertRaises(ValueError): list(tp.link_iter([a],r))
        for b in [a*np.nan,np.ones((1,3)),np.ones((1,1))]:
            with self.assertRaises(ValueError): list(tp.link_iter([a,b],1))
        with self.assertRaises(ValueError): list(tp.link_iter([(2,a),(2,a)],1))

    def test_boundary_and_ties(self):
        a=np.array([[0.,0.]])
        self.assertEqual(list(tp.link_iter([a,a+[1,0]],1))[-1][1],[1])
        for _ in range(5):
            self.assertEqual(list(tp.link_iter([a,np.zeros((2,2))],1))[-1][1],[0,1])

    def test_parallel_independence(self):
        rng = np.random.default_rng(42)
        movies = [rng.normal(size=(10, 40, d)) for d in [2,3,2,3]]
        self.assertEqual(tp.link_many(movies, 1, memory=1),
                         [list(tp.link_iter(m, 1, memory=1)) for m in movies])
