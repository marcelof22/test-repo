# ======================================================================================================================
##
# @file         mediumparameters/_mock_parser.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Mock parser.
#
# @version      1.2
#
# @date         10 December 2020 (created) \n
#               10 December 2020 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

# ----------------------------------------------------------------------------------------------------------------------
# =============================================== Mock Parser ==========================================================
# ----------------------------------------------------------------------------------------------------------------------

from mediumparameters import MediumParameters
from common import SimulationChains

import h5py
from enum import Enum
import os
from math import ceil
from numpy.linalg import norm

## MockParser class.
#  This is a subclass of the MediumParameters class.
#  Every input file named as 'mock-treatment-plan.h5' is considered as mock.
#  @param [in]  MediumParameters     Parent class.
class MockParser(MediumParameters):

    ## The initialization method.
    #  @param [in] fileType           (*string*) - file_type attribute defined in the HDF5 input planning file's header.
    #  @param [in] inputHdf5FilePath  (*string*) - Input file file including the input file name.
    def __init__(self, fileType, inputHdf5FilePath):
        self.inputType     = fileType
        self.inputFilePath = inputHdf5FilePath


# ----------------------------------------------------------------------------------------------------------------------

    ## The __call__ method implementation.
    #  Sets the workflowEnumObject.
    #  @raises IOError
    def __call__(self):
        try:
            # set the workflow name
            self.workflowEnumObject = SimulationChains.MOCK
        except Exception as e:
            raise

