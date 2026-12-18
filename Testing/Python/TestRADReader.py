import os
import struct
import tempfile
import numpy
import vtk
from vtk.util.numpy_support import vtk_to_numpy
import vtkbone
import unittest


class TestRADReader (unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup (self.directory.cleanup)
        self.filename = os.path.join (self.directory.name, 'test.rad')
        # A type-9 radiograph with an extra header block and signed pixels.
        self.header = bytearray(1024)
        self.header[:16] = b'CTDATA-HEADER_V1'
        struct.pack_into ('<i', self.header, 16, 9)
        struct.pack_into ('<3i', self.header, 44, 3, 2, 1)
        struct.pack_into ('<3i', self.header, 56, 301500, 401000, 0)
        struct.pack_into ('<i', self.header, 80, 4096)
        struct.pack_into ('<i', self.header, 144, 123456)
        struct.pack_into ('<i', self.header, 508, 1)
        self.pixels = numpy.array ([-32768, -7, 0, 1, 1234, 32767],
                                   dtype='<i2')
        with open(self.filename, 'wb') as f:
            f.write (self.header)
            f.write (self.pixels.tobytes())

    def test_data_on_points(self):
        reader = vtkbone.vtkboneRADReader()
        reader.SetFileName (self.filename)
        reader.DataOnCellsOff()
        reader.Update()
        self.assertEqual (reader.GetError(), 0)
        self.assertEqual (reader.GetDimension(), (3,2,1))
        self.assertEqual (reader.GetPosition(), (0,0,0))
        self.assertAlmostEqual (reader.GetReferenceLine(), 123.456)
        image = reader.GetOutput()
        self.assertEqual (image.GetDimensions(), (3,2,1))
        numpy.testing.assert_allclose (reader.GetElementSize(),
                                      (0.1005,0.2005,0.001))
        numpy.testing.assert_allclose (image.GetSpacing(),
                                      reader.GetElementSize())
        numpy.testing.assert_allclose (image.GetOrigin(),
                                      (0.05025,0.10025,0.0005))
        data = image.GetPointData().GetScalars()
        self.assertEqual (data.GetDataType(), vtk.VTK_SHORT)
        self.assertEqual (data.GetName(), 'RADData')
        self.assertEqual (data.GetNumberOfComponents(), 1)
        numpy.testing.assert_array_equal (vtk_to_numpy(data), self.pixels)
        self.assertIsNone (image.GetCellData().GetScalars())


    def test_read_errors(self):
        reader = vtkbone.vtkboneRADReader()
        reader.DataOnCellsOff()
        errors = []
        reader.AddObserver ('ErrorEvent', lambda obj, event: errors.append(event))
        reader.GetExecutive().AddObserver ('ErrorEvent', lambda obj, event: None)
        reader.Update()
        self.assertEqual (reader.GetError(), 1)
        self.assertTrue (errors)
        reader.SetFileName (self.filename)
        reader.Update()
        self.assertEqual (reader.GetError(), 0)
        reader.SetFileName (self.filename + '.missing')
        reader.Update()
        self.assertEqual (reader.GetError(), 1)
        # A short payload must fail in the information pass as well.
        with open(self.filename, 'wb') as f:
            f.write (self.header)
            f.write (b'\0')
        reader.SetFileName (self.filename)
        reader.Update()
        self.assertEqual (reader.GetError(), 1)


    def test_data_on_cells(self):
        reader = vtkbone.vtkboneRADReader()
        reader.SetFileName (self.filename)
        reader.DataOnCellsOn()
        reader.Update()
        image = reader.GetOutput()
        self.assertEqual (reader.GetError(), 0)
        self.assertEqual (reader.GetDimension(), (3,2,1))
        self.assertEqual (image.GetDimensions(), (4,3,2))
        self.assertEqual (image.GetNumberOfCells(), 6)
        self.assertEqual (image.GetOrigin(), (0,0,0))
        numpy.testing.assert_allclose (image.GetSpacing(),
                                      (0.1005,0.2005,0.001))
        self.assertAlmostEqual (reader.GetReferenceLine(), 123.456)
        numpy.testing.assert_array_equal (
            vtk_to_numpy(image.GetCellData().GetScalars()), self.pixels)
        self.assertIsNone (image.GetPointData().GetScalars())
        # Changing the association must not leave old cell scalars behind.
        reader.DataOnCellsOff()
        reader.Update()
        self.assertEqual (image.GetDimensions(), (3,2,1))
        self.assertIsNone (image.GetCellData().GetScalars())
        numpy.testing.assert_array_equal (
            vtk_to_numpy(image.GetPointData().GetScalars()), self.pixels)

    def test_default_on_points(self):
        reader = vtkbone.vtkboneRADReader()
        warnings = []
        reader.AddObserver ('WarningEvent', lambda obj, event: warnings.append(event))
        reader.SetFileName (self.filename)
        reader.Update()
        self.assertEqual (reader.GetDataOnCells(), 0)
        self.assertEqual (len(warnings), 1)
        self.assertEqual (reader.GetError(), 0)
        numpy.testing.assert_array_equal (
            vtk_to_numpy(reader.GetOutput().GetPointData().GetScalars()),
            self.pixels)

    def test_information(self):
        # No extra header block, padded payload, and a negative reference line.
        struct.pack_into ('<i', self.header, 508, 0)
        struct.pack_into ('<i', self.header, 144, -12345)
        with open(self.filename, 'wb') as f:
            f.write (self.header[:512])
            f.write (self.pixels.tobytes())
            f.write (bytes(500))
        reader = vtkbone.vtkboneRADReader()
        reader.SetFileName (self.filename)
        reader.DataOnCellsOff()
        reader.UpdateInformation()
        self.assertEqual (reader.GetError(), 0)
        self.assertEqual (reader.GetDimension(), (3,2,1))
        self.assertAlmostEqual (reader.GetReferenceLine(), -12.345)
        self.assertIn ('ReferenceLine (mm):', str(reader))
        reader.Update()
        numpy.testing.assert_array_equal (
            vtk_to_numpy(reader.GetOutput().GetPointData().GetScalars()),
            self.pixels)

    def test_invalid_headers(self):
        for offset, value in ((16,3), (44,0), (52,2), (56,0), (508,-1)):
            with self.subTest(offset=offset):
                header = bytearray(self.header)
                struct.pack_into ('<i', header, offset, value)
                with open(self.filename, 'wb') as f:
                    f.write (header)
                    f.write (self.pixels.tobytes())
                reader = vtkbone.vtkboneRADReader()
                reader.DataOnCellsOff()
                errors = []
                reader.AddObserver ('ErrorEvent', lambda obj, event: errors.append(event))
                reader.GetExecutive().AddObserver ('ErrorEvent', lambda obj, event: None)
                reader.SetFileName (self.filename)
                reader.Update()
                self.assertEqual (reader.GetError(), 1)
                self.assertTrue (errors)

    def test_truncated_after_information(self):
        reader = vtkbone.vtkboneRADReader()
        reader.DataOnCellsOff()
        reader.SetFileName (self.filename)
        reader.UpdateInformation()
        self.assertEqual (reader.GetError(), 0)
        with open(self.filename, 'wb') as f:
            f.write (self.header)
        errors = []
        reader.AddObserver ('ErrorEvent', lambda obj, event: errors.append(event))
        reader.GetExecutive().AddObserver ('ErrorEvent', lambda obj, event: None)
        reader.Update()
        self.assertEqual (reader.GetError(), 1)
        self.assertTrue (errors)


if __name__ == '__main__':
    unittest.main()
