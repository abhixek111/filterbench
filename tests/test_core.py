import math
import unittest
from filterbench import RCFilter, preferred_values, select, sweep

class FilterTests(unittest.TestCase):
    def test_cutoff_and_phase(self):
        for kind, phase in (("lowpass",-45),("highpass",45)):
            f=RCFilter(kind,1000,1e-6)
            self.assertAlmostEqual(f.cutoff,159.154943,places=5)
            h=f.response(f.cutoff)
            self.assertAlmostEqual(abs(h),1/math.sqrt(2))
            self.assertAlmostEqual(math.degrees(math.atan2(h.imag,h.real)),phase)
    def test_dc(self):
        self.assertAlmostEqual(RCFilter("lowpass",1,1).response(0),1+0j)
        self.assertAlmostEqual(RCFilter("highpass",1,1).response(0),0j)
    def test_loaded_lowpass(self):
        f=RCFilter("lowpass",1000,1e-6,1000,2000)
        self.assertAlmostEqual(f.gain,.5)
        self.assertAlmostEqual(f.equivalent_r,1000)
        self.assertAlmostEqual(abs(f.response(f.cutoff)),.5/math.sqrt(2))
    def test_loaded_highpass(self):
        f=RCFilter("highpass",2000,1e-6,1000,2000)
        self.assertAlmostEqual(f.gain,.5)
        self.assertAlmostEqual(f.equivalent_r,2000)
    def test_corner_bounds(self):
        f=RCFilter("lowpass",1000,1e-6)
        vals=[x.cutoff for x in f.corners(.05,.1)]
        self.assertAlmostEqual(min(vals),f.cutoff/(1.05*1.1))
        self.assertAlmostEqual(max(vals),f.cutoff/(.95*.9))
    def test_preferred_values(self):
        self.assertIn(4.7e-6,preferred_values(12,1e-6,10e-6))
        self.assertTrue(all(100<=x<=1000 for x in preferred_values(24,100,1000)))
    def test_selection(self):
        result=select("lowpass",1000,count=4)
        self.assertEqual(len(result),4)
        self.assertLess(abs(result[0].cutoff-1000)/1000,.03)
        errs=[abs(math.log(x.cutoff/1000)) for x in result]
        self.assertEqual(errs,sorted(errs))
    def test_sweep(self):
        rows=list(sweep(RCFilter("lowpass",1000,1e-6),10,1000,3))
        self.assertEqual([x[0] for x in rows],[10,100,1000])
        self.assertGreater(rows[0][2],rows[2][2])
    def test_netlist(self):
        f=RCFilter("highpass",2000,1e-6,1000,2000)
        s=f.netlist(10,1000)
        self.assertIn("Rsource in n1 1000",s)
        self.assertIn("C1 n1 out 1e-06",s)
        self.assertIn("Rload out 0 2000",s)
        self.assertIn(".ac dec 100 10 1000",s)
    def test_validation(self):
        for args in (("lowpass",0,1),("bad",1,1),("lowpass",1,float("nan"))):
            with self.assertRaises(ValueError): RCFilter(*args)
        with self.assertRaises(ValueError): RCFilter("lowpass",1,1).corners(1,.1)
        with self.assertRaises(ValueError): list(sweep(RCFilter("lowpass",1,1),0,10,3))

if __name__=="__main__": unittest.main()
