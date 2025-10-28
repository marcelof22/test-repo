# ======================================================================================================================
##
# @file         mediumparameters/_neurostim_parser.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Parser of medium parameters for different input planning files.
#
# @version      1.3
#
# @date         24 August 2020 (created) \n
#               16 May    2023 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

# ----------------------------------------------------------------------------------------------------------------------
# ==================================== Medium Parameters Parser for Neurostim ==========================================
# ----------------------------------------------------------------------------------------------------------------------

from mediumparameters import MediumParameters
from common import SimulationChains, ProgType

import h5py
from enum import Enum
import os
from math import ceil
from numpy.linalg import norm
from sys import maxsize

## NeurostimParser class.
#  This is a subclass of the MediumParameters class.
#  The readParams method is overridden here.
#  @param [in]  MediumParameters     Parent class.
class NeurostimParser(MediumParameters):

    ## The initialization method.
    #  @param [in] fileType           (*string*) - file_type attribute defined in the HDF5 input planning file's header.
    #  @param [in] inputHdf5FilePath  (*string*) - Input file file including the input file name.
    def __init__(self, fileType, inputHdf5FilePath):
        self.inputType     = fileType
        self.inputFilePath = inputHdf5FilePath

    ## The Nomenclature overridden class.
    #  This class defines the file-specific names for variable being parsed from the file.
    #  @param [in]  Enum     Enum from the enum module.
    class Nomenclature(Enum):
        # number of sonications and sonication parameters
        SONICATIONS                  = 'sonications'
        SONICATION_DRIVING_FREQUENCY = 'sonications/%d/sonication_parameters/driving_frequency'
        PULSE_SEQ_ON_OFF_TIME        = 'sonications/%d/sonication_parameters/pulse_sequence_on_off_time'
        PULSE_SEQ_REPEATS            = 'sonications/%d/sonication_parameters/pulse_sequence_repeats'
        # grid parameters
        DOMAIN_SIZE                  = 'settings/grid/domain_size'
        REF_SOUND_SPEED              = 'settings/grid/reference_sound_speed'
        #REF_DIFFUSION_COEF           = 'settings/grid/reference_diffusion_coefficient'
        POINTS_PER_WAVELENGTH        = 'settings/grid/points_per_wavelength'
        # run flags
        AB_RUN_FLAG                  = 'settings/aberration_correction/run_flag'
        FW_RUN_FLAG                  = 'settings/forward_planning/run_flag'
        TH_RUN_FLAG                  = 'settings/thermal/run_flag'
        # aberration correction settings
        AB_METHOD                    = 'settings/aberration_correction/method'
        AB_GRID_TRAVERSALS           = 'settings/aberration_correction/grid_traversals'
        # forward planning settings
        FW_METHOD                    = 'settings/forward_planning/method'
        FW_GRID_TRAVERSALS           = 'settings/forward_planning/grid_traversals'
        # thermal simulation settings
        LINKED_SONICATIONS_FLAG      = 'settings/thermal/linked_sonications_flag'
        # medium parameters
        AB_ABSORPTION_TEST           = 'settings/aberration_correction/absorbing_flag'
        FW_ABSORPTION_TEST           = 'settings/forward_planning/absorbing_flag'
        AB_LINEARITY_TEST            = 'settings/aberration_correction/nonlinear_flag'
        FW_LINEARITY_TEST            = 'settings/forward_planning/nonlinear_flag'
        AB_ELASTIC_TEST              = 'settings/aberration_correction/elastic_flag'
        FW_ELASTIC_TEST              = 'settings/forward_planning/elastic_flag'

    # magic number used for number of time steps estimation (also used for old REF_DIFFUSION_COEF)
    MAGIC_CFL                    = 0.1

# ----------------------------------------------------------------------------------------------------------------------
# ------------------------------------- Define specific variables and getters ------------------------------------------

    ## @var _aberCorSimTimeSteps
    #  Number of time steps for aberration correction simulation.
    #  Defined as a list if more than one sonication.
    #  Default value is 0. If run_flag is set to zero, then this value is set to zero as well.
    _aberCorSimTimeSteps = 0

    ## @var _forwPlanSimTimeSteps
    #  Number of time steps for forward planning simulation.
    #  Defined as a list if more than one sonication.
    #  Default value is 0. If run_flag is set to zero, then this value is set to zero as well.
    _forwPlanSimTimeSteps = 0

    ## @var _thermalSimTimeSteps
    #  Number of time steps for thermal simulation.
    #  Defined as a list if more than one sonication.
    #  Default value is 0. If run_flag is set to zero, then this value is set to zero as well.
    _thermalSimTimeSteps = 0

    ## Overridden default getter of a number of simulation time steps.
    #  @param   self            The object pointer.
    #  @param   simulationType  (*common.ProgType*) Progtype object.
    #  @rtype   int | list
    #  @return  Number of time steps, returned as a list if more than one sonication.
    @property
    def timeSteps(self, simulationType):
        raise NotImplementedError("Please, use specialized methods: timeStepsAb, timeStepsFw, timeStepsTh.")
        return(None)

    ## Public method that returns a number of simulation time steps for a given simulationType.
    #  @param   self            The object pointer.
    #  @param   simulationType  (*common.ProgType*) Progtype object.
    #  @rtype   int | list
    #  @return  Number of time steps, returned as a list if more than one sonication.
    def getTimeSteps(self, simulationType):
        if simulationType == ProgType.FORWARD_PLANNING_SIMULATION:
            return(self.timeStepsFw)
        elif simulationType == ProgType.ABERRATION_CORRECTION_SIMULATION:
            return(self.timeStepsAb)
        elif simulationType == ProgType.THERMAL_SIM:
            return(self.timeStepsTh)
        else:
            raise Exception("%s: Unknown simulation type %s" % (self.__class__.__name__, simulationType))

    ## Getter of a number of time steps for aberration correction simulation.
    #  @param   self The object pointer.
    #  @rtype   int | list
    #  @return  Number of time steps, returned as a list if more than one sonication.
    @property
    def timeStepsAb(self):
        return(self._aberCorSimTimeSteps)

    ## Getter of a number of time steps for forward planning simulation.
    #  @param   self The object pointer.
    #  @rtype   int | list
    #  @return  Number of time steps, returned as a list if more than one sonication.
    @property
    def timeStepsFw(self):
        return(self._forwPlanSimTimeSteps)

    ## Getter of a number of time steps for thermal simulation.
    #  @param   self The object pointer.
    #  @rtype   int | list
    #  @return  Number of time steps, returned as a list if more than one sonication.
    @property
    def timeStepsTh(self):
        return(self._thermalSimTimeSteps)

# ----------------------------------------------------------------------------------------------------------------------

    ## The __call__ method implementation.
    #  This method parses the input file and stores particular medium parameters.
    #  @raises IOError
    def __call__(self):
        h5FileHandler = None
        try:
            # set the workflow name
            self.workflowEnumObject = SimulationChains.NEUROSTIM
            # create a handler to the HDF5 file
            h5FileHandler           = h5py.File(self.inputFilePath, 'r')
            # --------------------------------- get a number of sonications --------------------------------------------
            self.sonications        = len(h5FileHandler[self.Nomenclature.SONICATIONS.value].keys())
            if self.sonications > 1:
                self._aberCorSimTimeSteps  = [0] * self.sonications
                self._forwPlanSimTimeSteps = [0] * self.sonications
                self._thermalSimTimeSteps  = [0] * self.sonications

            # get dimensions
            domainSize              = h5FileHandler[self.Nomenclature.DOMAIN_SIZE.value][0,0,:]
            # ------------------------------ convert domain size to grid points ----------------------------------------
            frequencies = []
            for s in range(self.sonications):
                idx = self.Nomenclature.SONICATION_DRIVING_FREQUENCY.value % (s + 1)
                frequencies.append(h5FileHandler[idx][0, 0, 0])
            # get the maximum driving frequency
            maxFrequency = max(frequencies)
            dx = h5FileHandler[self.Nomenclature.REF_SOUND_SPEED.value][0, 0, 0] / \
                 (maxFrequency * h5FileHandler[self.Nomenclature.POINTS_PER_WAVELENGTH.value][0, 0, 0])
            # rounding to even
            Nx              = round(domainSize[0] / dx + 1)
            Ny              = round(domainSize[1] / dx + 1)
            Nz              = round(domainSize[2] / dx + 1)
            self.dimensions = [Nx, Ny, Nz]
            # calculate real dimensions for simulation
            self.dimensions = self._calculatePML(self.dimensions)

            # --------------------------------- get a number of timesteps ----------------------------------------------
            # (1) aberration correction simulation
            if h5FileHandler[self.Nomenclature.AB_RUN_FLAG.value][0, 0, 0] and \
                    h5FileHandler[self.Nomenclature.AB_METHOD.value][0, 0, 0] != 3:
                # loop over sonications
                dt = []
                for i in range(self.sonications):
                    # compute points per temporal period (to nearest integer)
                    ppp = ceil(h5FileHandler[self.Nomenclature.POINTS_PER_WAVELENGTH.value][0, 0, 0]
                               / self.MAGIC_CFL)

                    # compute corresponding time spacing
                    dt.append(1 / (ppp * frequencies[i]))
                    # calculate number of time steps
                    timeSteps = ceil(h5FileHandler[self.Nomenclature.AB_GRID_TRAVERSALS.value][0, 0, 0] *
                                            norm(domainSize) /
                                            (h5FileHandler[self.Nomenclature.REF_SOUND_SPEED.value][0, 0, 0] * dt[i]))
                    if self.sonications > 1:
                        self._aberCorSimTimeSteps[i] = int(timeSteps)
                    else:
                        self._aberCorSimTimeSteps    = int(timeSteps)

            # (2) forward planning simulation
            if h5FileHandler[self.Nomenclature.FW_RUN_FLAG.value][0, 0, 0]:
                # loop over sonications
                dt = []
                for i in range(self.sonications):
                    # compute points per temporal period (to nearest integer)
                    ppp = ceil(h5FileHandler[self.Nomenclature.POINTS_PER_WAVELENGTH.value][0, 0, 0]
                               / self.MAGIC_CFL)

                    # compute corresponding time spacing
                    dt.append(1 / (ppp * frequencies[i]))
                    # calculate number of time steps
                    timeSteps = ceil(h5FileHandler[self.Nomenclature.FW_GRID_TRAVERSALS.value][0, 0, 0] *
                                            norm(domainSize) /
                                            (h5FileHandler[self.Nomenclature.REF_SOUND_SPEED.value][0, 0, 0] * dt[i]))
                    if self.sonications > 1:
                        self._forwPlanSimTimeSteps[i] = int(timeSteps)
                    else:
                        self._forwPlanSimTimeSteps    = int(timeSteps)

            # (3) thermal simulation
            if h5FileHandler[self.Nomenclature.TH_RUN_FLAG.value][0, 0, 0]:
                # loop over sonications
                dt = []
                for i in range(self.sonications):
                    # calculate time step size
                    dt.append(self.MAGIC_CFL * (dx * dx) / self.MAGIC_CFL)
                    # convert the pulse sequency to time steps
                    #onOffTimeList = h5FileHandler[(self.Nomenclature.PULSE_SEQ_ON_OFF_TIME.value % (i + 1))][0, 0, :]
                    #pulseSeq2timeStepsList = [ceil(t / dt[i]) for t in onOffTimeList]

                    # sum over the pulse sequence and multiply by repeats to get total
                    # time steps for current sonications
                    #timeSteps = sum(pulseSeq2timeStepsList) * \
                    #            h5FileHandler[self.Nomenclature.PULSE_SEQ_REPEATS.value % (i + 1)][0, 0, 0]
                    timeSteps = 1 # bandaid
                    if self.sonications > 1:
                        self._thermalSimTimeSteps[i] = int(timeSteps)
                    else:
                        self._thermalSimTimeSteps    = int(timeSteps)

            # ------------------------------------- get medium properties ----------------------------------------------
            # read them either from aberration correction or forward planning
            try:
                # todo absorption flag is no more boolean
                self.isAbsorptive = bool(h5FileHandler[self.Nomenclature.AB_ABSORPTION_TEST.value][0, 0, 0])
            except KeyError:
                self.isAbsorptive = bool(h5FileHandler[self.Nomenclature.FW_ABSORPTION_TEST.value][0, 0, 0])
            except:
                raise
            try:
                self.isLinear = not h5FileHandler[self.Nomenclature.AB_LINEARITY_TEST.value][0, 0, 0]
            except KeyError:
                self.isLinear = not h5FileHandler[self.Nomenclature.FW_LINEARITY_TEST.value][0, 0, 0]
            except:
                raise
            try:
                self.isElastic = h5FileHandler[self.Nomenclature.AB_ELASTIC_TEST.value][0, 0, 0]
            except KeyError:
                self.isElastic = h5FileHandler[self.Nomenclature.FW_ELASTIC_TEST.value][0, 0, 0]
            except:
                raise
            # the medium is always heterogeneous
            self.isHomogeneous = False
        except Exception as e:
            print(str(e))
            raise IOError
        finally:
            if h5FileHandler != None:
                h5FileHandler.close()

# ----------------------------------------------------------------------------------------------------------------------
    ## Finds the size of the perfectly matched layer (PML) that gives an overall grid size with the smallest prime factors.
    #  @param   [in]    self                    The object pointer.
    #  @param   [in]    originalDomainSize     (*list*) - The object pointer.
    #  @rtype   list
    #  @return  New number of grid points for X, Y, Z.
    def _calculatePML(self, originalDomainSize):
        pmlRange    = range(10, 40 + 1)  # <10; 40>
        maxFactorsX = []
        maxFactorsY = []
        maxFactorsZ = []
        # loop over different sizes of PML
        for index, val in enumerate(pmlRange):
            maxFactorsX.append((max(self._getPrimeFactors(originalDomainSize[0] + 2 * val)), index))
            maxFactorsY.append((max(self._getPrimeFactors(originalDomainSize[1] + 2 * val)), index))
            maxFactorsZ.append((max(self._getPrimeFactors(originalDomainSize[2] + 2 * val)), index))

        newX = originalDomainSize[0] + 2 * pmlRange[self._getBestDimensionSize(maxFactorsX)[1]]
        newY = originalDomainSize[1] + 2 * pmlRange[self._getBestDimensionSize(maxFactorsY)[1]]
        newZ = originalDomainSize[2] + 2 * pmlRange[self._getBestDimensionSize(maxFactorsZ)[1]]
        return(newX, newY, newZ)

    ## Gets the smallest factor and inder to PML constants.
    #  @param   [in]    self        The object pointer.
    #  @param   [in]    maxFactors  (*list*) - List of max factor and PML index pairs.
    #  @rtype   tuple
    #  @return  A tuple of the smallest prime factor and corresponding index to PML numbers.
    def _getBestDimensionSize(self, maxFactors):
        minFactorIdx = (maxsize, 0)
        for maxFactor, index in maxFactors:
            if maxFactor < minFactorIdx[0]:
                minFactorIdx = (maxFactor, index)
        return(minFactorIdx)

    ## Gets prime factor of a given number.
    #  @param   [in]    self     The object pointer.
    #  @param   [in]    number  (*int*) - A number to factorize.
    #  @rtype   list
    #  @return  List of prime factors.
    def _getPrimeFactors(self, number):
        factors = []
        prime = 2  # start with the smallest prime
        while (number > 1):

            if (number % prime == 0):
                factors.append(prime)
                number = number / prime
            else:
                prime = prime + 1
        return(factors)