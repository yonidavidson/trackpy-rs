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
                out=list(tp.link_iter([(-4,a),(gap-3,a)],1,memory=mem,gap_policy="frames"))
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
        self.assertEqual(list(tp.link_iter([a,a+[1,0]],1))[-1][1],[0])
        for _ in range(5):
            self.assertEqual(list(tp.link_iter([a,np.zeros((2,2))],1))[-1][1],[0,1])

    def test_parallel_independence(self):
        rng = np.random.default_rng(42)
        movies = [rng.normal(size=(10, 40, d)) for d in [2,3,2,3]]
        self.assertEqual(tp.link_many(movies, 1, memory=1),
                         [list(tp.link_iter(m, 1, memory=1)) for m in movies])

    def test_frame_validation(self):
        for v in (0.25, np.nan, np.inf, True, "1", pd.NA, 2**63, -2**63-1, float(2**63)):
            with self.subTest(v=v), self.assertRaises(ValueError):
                tp.link(pd.DataFrame(dict(frame=[v], x=[0], y=[0])), 1)
        for frames in ([0., 1.], np.array([2**63-2, 2**63-1], dtype='uint64'),
                       pd.Series([-(2**63), 2**63-1], dtype='Int64')):
            f = pd.DataFrame(dict(frame=frames, x=[1, 2], y=[1, 1]))
            self.assertEqual(tp.link(f, 1).frame.tolist(), list(frames))
        self.assertEqual(len(tp.link(f.iloc[:0], 1)), 0)

    def test_observation_memory(self):
        p = np.zeros((1, 2))
        self.assertEqual(list(tp.link_iter([(1,p),(4,p)],1)), [(1,[0]),(4,[0])])
        self.assertEqual(list(tp.link_iter([(1,p),(2,p[:0]),(4,p)],1))[-1], (4,[1]))
        d = pd.DataFrame(dict(frame=[1, 4], x=0, y=0))
        self.assertEqual(tp.link(d, 1).particle.tolist(), [0, 1])
        self.assertEqual(tp.link(d, 1, gap_policy="observations").particle.tolist(), [0, 0])
        with self.assertRaises(ValueError):
            list(tp.link_iter([(1.1, p)], 1))

    def test_cutoff_and_non_edges(self):
        a = np.array([[0., 0.], [2., 0.]])
        for d, expected in [(1., [0,1]), (1.00001, [1,2])]:
            b = np.array([[d,0.], [2+d,0.]])
            self.assertEqual(list(tp.link_iter([a,b],1))[-1][1], expected)
        self.assertEqual(list(tp.link_iter([a,a+[0,2]],(1,2)))[-1][1],[0,1])

    def test_predictor_uses_actual_positions_and_times(self):
        def drift(t, particles):
            self.assertEqual([p.track.id for p in particles], [0])
            return (p.pos + [2*(t-p.t),0] for p in particles)
        movie = [(5, [[0,0]]), (8, [[6.4,0]]), (9,np.empty((0,2))), (10,[[10.8,0]])]
        out = list(tp.link_iter(movie, .5, predictor=drift, memory=1))
        self.assertEqual(out, [(5,[0]),(8,[0]),(9,[]),(10,[0])])

    def test_metric_with_and_without_prediction(self):
        def periodic(a,b):
            return np.linalg.norm((a-b+5)%10-5)
        movie = [[[9.8,0]], [[0.2,0]]]
        self.assertEqual(list(tp.link_iter(movie,.5,dist_func=periodic))[-1][1],[0])
        def drift(t, ps):
            return [p.pos + [.4,0] for p in ps]
        self.assertEqual(list(tp.link_iter(movie,.1,dist_func=periodic,predictor=drift))[-1][1],[0])

    def test_adaptive_local_only(self):
        line = np.column_stack((np.arange(16)*.8, np.zeros(16)))
        a = np.vstack((line, [40,0]))
        b = np.vstack((line+.01, [40.9,0]))
        result = list(tp.link_iter([a,b],1,adaptive_stop=.25,adaptive_step=.5))
        self.assertEqual(result[-1][1], list(range(17)))
        with self.assertRaisesRegex(ValueError, "adaptive_stop"):
            list(tp.link_iter([a,a],1,adaptive_stop=.9))

    def test_invalid_options(self):
        for kw in (dict(predictor=lambda t,p: []), dict(predictor=lambda t,p: [[np.nan,0]]),
                   dict(dist_func=lambda a,b:-1), dict(dist_func=lambda a,b:np.nan),
                   dict(adaptive_stop=.2,adaptive_step=1),dict(adaptive_stop=-1),
                   dict(gap_policy="other")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                list(tp.link_iter([[[0.,0.]], [[1.,0.]]],1,**kw))

    def test_step_error_is_atomic(self):
        p = np.array([[0., 1.]])
        engine = tp.Linker([1., 1.], 0)
        self.assertEqual(engine.step(1, p), [0])
        with self.assertRaises(ValueError):
            engine.step(2, p, distances=np.array([[np.nan]]))
        self.assertEqual(engine.step(2, p), [0])

    def test_table_predictor_and_stream_policy(self):
        points = pd.DataFrame(dict(frame=[2, 5], x=[0., 6.], y=0.))
        def drift(t, particles):
            return [p.pos + [0, 2*(t-p.t)] for p in particles]
        out = tp.link(points, .1, memory=2, predictor=drift)
        self.assertEqual(out.particle.tolist(), [0, 0])
        self.assertEqual(tp.link(points, .1, predictor=drift).particle.tolist(), [0, 1])
