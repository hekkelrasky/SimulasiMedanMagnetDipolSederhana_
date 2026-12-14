import math
import unittest
import model as m


class Uji(unittest.TestCase):
    def test_a_ekuator_dan_kutub(self):
        self.assertAlmostEqual(m.model_a(0, 0, 0)["B"], 30)
        r = m.model_a(90, 0, 0)
        self.assertAlmostEqual(r["B"], 60)
        self.assertAlmostEqual(r["I"], 90)

    def test_a_hukum_kubik(self):
        self.assertAlmostEqual(m.model_a(30, 0, m.R)["B"], m.model_a(30, 0, 0)["B"] / 8)

    def test_b_nilai_acuan(self):
        r = m.model_b(0, 0, 0)                      # X = -g10, Y = -h11, Z = -2 g11
        for k, v in (("X", 29.4048), ("Y", -4.6525), ("Z", 2.9018)):
            self.assertAlmostEqual(r[k], v)

    def test_b_kutub_geomagnetik(self):
        r = m.model_b(m.POLE_LAT, m.POLE_LON, 0)
        self.assertAlmostEqual(r["F"], 2 * m.M / 1000)
        self.assertAlmostEqual(r["I"], 90, places=4)
        self.assertIsNone(r["D"])

    def test_identitas(self):
        for c in ((-6.9, 107.6, 0.7), (51.5, -0.1, 100), (-90, 180, 400), (45, -120, -10)):
            r = m.model_b(*c)
            self.assertAlmostEqual(r["F"], math.sqrt(r["X"]**2 + r["Y"]**2 + r["Z"]**2))

    def test_validasi(self):
        for c in ((91, 0, 0), (0, 181, 0), (0, 0, -6371), ("a", 0, 0), (0, 0, "nan")):
            with self.assertRaises(ValueError):
                m.validasi(*c)
        self.assertEqual(m.validasi("-6,9", "107", "0"), [-6.9, 107.0, 0.0])


if __name__ == "__main__":
    unittest.main()
