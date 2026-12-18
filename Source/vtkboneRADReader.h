/*=========================================================================

  Copyright (c) 2010-2025, Numerics88 Solutions.
  http://www.numerics88.com/

  Copyright (c) Eric Nodwell and Steven K. Boyd
  See Copyright.txt for details.

     This software is distributed WITHOUT ANY WARRANTY; without even
     the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR
     PURPOSE.  See the above copyright notice for more information.
=========================================================================*/

/*! @class   vtkboneRADReader
    @brief   read Scanco .rad files.

 vtkboneRADReader is a source object that reads Scanco .rad files.

 vtkboneRADReader creates vtkImageData datasets.

 The result is a single radiograph plane with signed short scalars in native
 row order (X fastest).  No intensity scaling or reference line is applied.
 Spacing and origin are in mm.  Z spacing is 0.001 mm.
 
 This reader can put the data on the PointData scalars or on the CellData 
 scalars.  The Cell scalars are more natural for Finite Element models,
 as the points represent the center value of voxels.  In particular, for
 using the threshold filter for example, it is typically necessary to put
 the data on the Cell scalars.  However, vtkImageData is easier to use with
 the data on the Points (many of its methods assume this).  This reader
 therefore supports both.  The origin is shifted by 1/2 a voxel relative to
 the zero cell origin if the data is placed on Points.  (i.e. the points are
 located where cell centers would be if the data were placed on the cells).
 This is so that rendering will be in consistent coordinate frames.  
 */

#ifndef __vtkboneRADReader_h
#define __vtkboneRADReader_h

#include "vtkImageAlgorithm.h"
#ifdef N88_BUILD_AS_PARAVIEW_PLUGIN
#define VTKBONE_EXPORT VTK_EXPORT
#else
#include "vtkboneWin32Header.h"
#endif

// Forward declarations
class vtkImageData;
class vtkMath;

class VTKBONE_EXPORT vtkboneRADReader : public vtkImageAlgorithm
{
public:
  static vtkboneRADReader *New();
  vtkTypeMacro(vtkboneRADReader, vtkImageAlgorithm);
  void PrintSelf(ostream& os, vtkIndent indent) override;

  //@{
  /*! Set/Get the name of the file to read. */
  vtkSetStringMacro(FileName);
  vtkGetStringMacro(FileName);
  //@}

  //@{
  /*! Set/Get flag to specify whether data should be on cells or on points. */
  vtkSetMacro(DataOnCells, int);
  vtkGetMacro(DataOnCells, int);
  vtkBooleanMacro(DataOnCells, int);
  //@}

  //@{
  /*! Was there an error on the last read performed? */
  vtkGetMacro(Error, int);
  //@}

  //@{
  /*! Get RAD Dimension. */
  vtkGetVector3Macro(Dimension, int);
  //@}

  //@{
  /*! Get RAD Position.  Always zero; no scanner registration is inferred. */
  vtkGetVector3Macro(Position, int);
  //@}

  //@{
  /*! Get RAD Element Size.  Units are mm. */
  vtkGetVector3Macro(ElementSize, double);
  //@}

  //@{
  /*! Get the reference line in mm.  This is scanner metadata. */
  vtkGetMacro(ReferenceLine, double);
  //@}

protected:
  vtkboneRADReader();
  ~vtkboneRADReader();

  int RequestInformation(vtkInformation* request,
                         vtkInformationVector** inputVector,
                         vtkInformationVector* outputVector) override;
  int RequestData(vtkInformation*,
                  vtkInformationVector**,
                  vtkInformationVector*) override;

  char *FileName;
  int DataOnCells;  // Flag to put data on cells instead of points.

  int Dimension[3];
  int Position[3];
  double ElementSize[3];
  double ReferenceLine;

  int Error;

private:
  // Prevent compiler from making default versions of these.
  vtkboneRADReader(const vtkboneRADReader&);
  void operator=(const vtkboneRADReader&);
};

#endif
