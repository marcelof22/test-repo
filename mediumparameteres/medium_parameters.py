
# ======================================================================================================================
##
# @file         mediumparameters/medium_parameters.py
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
# @date         21 August   2020 (created) \n
#               03 November 2021 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

# ----------------------------------------------------------------------------------------------------------------------
# =========================================== Medium Parameters Class ==================================================
# ----------------------------------------------------------------------------------------------------------------------

from abc import ABC, abstractmethod
from enum import Enum
import h5py
import os
import logging

## The Medium Parameters class.
#  Parses and holds medium parameters from different input planning (HDF5) files.
#  Defines enumeration class with input types.
#  @param [in] (*Object*) Base Class.
class MediumParameters(ABC):

    ## @var logger
    #  Class attribute.
    logger = logging.getLogger(__name__)

    ## @var _fileTypes
    #  A list of all supported input type names.
    #  _fileTypes are names used in headers of HF5 input files and defined in the SAD document.
    _fileTypes         = ['k-Plan Treatment Plan Specification', 'k-Plan Treatment Plan Results']

    ## @var _workflowTypes
    #  A list of all supported workflow type names.
    #  _workflowTypes are names used in headers of HF5 input files and defined in the SAD document.
    #  'default' value is temporarily used for the neurostimulation workflow.
    _workflowTypes     = ['default', 'hifu', 'input', 'mock']

    ## @var _workflowTypesCodeRepr
    #  A list of strings that represent a workflow type in _workflowTypes.
    #  _workflowTypesCodeRepr is used for naming in code.
    _workflowTypesCodeRepr = ['neurostim', 'hifu', 'kwave', 'mock']

    ## The InputTypeBase enumeration class.
    #  This class defines several static method to read keys and values.
    #  @param [in]  Enum     Enum from the enum module.
    class InputTypeBase(Enum):
        ## Get the representation of item used in the code.
        #  @param   [in] Enum object  (*enum*) - Item of the class.
        #  @rtype   string
        #  @return  A string defining the class item's name in code.
        @staticmethod
        def getCodeRepr(enumItem):
            return(enumItem.value)

        ## Get the representation of item used as an identificator in input planning file.
        #  @param   [in] Enum object  (*enum*) - Item of the class.
        #  @rtype   string
        #  @return  A string representing the workflow and the planning file identifier.
        @staticmethod
        def getFileRepr(enumItem):
            return(enumItem.name.lower())

        ## Get the representation of item used in the code.
        #  @param   [in] Enum object  (*enum*) - Item of the class.
        #  @rtype   string
        #  @return  A string defining the class item.
        @staticmethod
        def getEnumName(enumItem):
            return(enumItem.name)

    # Create a tuple of file type and its representation in code
    _enumTuple = [(x.upper(), y) for x, y in zip(_workflowTypes, _workflowTypesCodeRepr)]

    ## The InputType Enumeration class
    #  Defines what input workflow type (based on the workflow_type attribute in a header of the HDF5 input file) is
    #  mapped on which parser class (_workflowTypesCodeRepr).
    #  @param [in] name     (*string*) - Name of the class.
    #  @param [in] data     (*list*) - List of tuples containing pairs - key, value.
    #  @param [in] type     (*object*) - Parent class.
    InputType = Enum('InputType', _enumTuple, type=InputTypeBase)

    ## @var _inputType
    #  InputType instance of the concrete input file.
    _inputType = None

    # ------------------------------------------------------------------------------------------------------------------

    ## The FileExtension enumeration class.
    #  This class defines all supported file extensions. Based on the file type, the factory() method determines
    #  what class will be instantiated.
    #  @param [in]  Enum     Enum from the enum module.
    class FileExtension(Enum):
        HDF5    = '.h5'
        MATLAB  = '.m'

        @classmethod
        def getValuesList(cls):
            return(list(map(lambda c: c.value, cls)))

    # ------------------------------------------------------------------------------------------------------------------

    ## The Errors enumeration class.
    #  This class defines error messages for error that may occur while parsing the file.
    #  @param [in]  Enum     Enum from the enum module.
    class Errors(Enum):
        FILE_ERR     = 'Could not open the input file.'
        PARAM_ERR    = 'Could not read \'%s\' parameter.'
        INPUT_ERR    = 'Could not read the input file header.'
        WORKFLOW_ERR = 'Workflow type not recognized.'
        EXT_ERR      = 'File extension not supported: %s.'

    ## @var _errMsg
    #  An error string. This string is stored in the database if the parser crashes.
    _errMsg = None

    ## Getter of the error message.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Error message.
    @property
    def errorMessage(self):
        return(self._errMsg)

    ## Setter of the error message.
    #  @param       self             The object pointer.
    #  @param [in]  msg  (*string*) - Error message.
    @errorMessage.setter
    def errorMessage(self, msg):
        self._errMsg = msg

    ## Base class for dedicated exceptions.
    #  @param [in]  Exception   (*Exception*) - Parent class.
    class MediumParameterException(Exception):
        ## Init function.
        #  @param [in]  message    (*string*) - Error string.
        def __init__(self, message):
            if message:
                self._message = message
            else:
                self._message = None
            super().__init__(MediumParameters.errorMessage)

        @property
        def message(self):
            return(self._message)

        def __str__(self):
            if self._message is not None:
                return("MediumParameterException: %s" % self._message)
            else:
                return("MediumParameterException")




    # ------------------------------------------------------------------------------------------------------------------

    ## The Nomenclature enumeration class.
    #  This class defines the file-specific names for variable being parsed from the file.
    #  This class is meant to be overridden in each concrete class.
    #  @param [in]  Enum     Enum from the enum module.
    class Nomenclature(Enum):
        HDF5_FILETYPE        = 'file_type'
        HDF5_WORKFLOWTYPE    = 'workflow_type'
        HDF5_APPLICATIONTYPE = 'application_type'
        UTF8                 = 'utf-8'

    # ------------------------------------------------------------------------------------------------------------------

    ## @var _isAbsorptive
    #  Medium is absortive. Boolean value, set to False by default.
    _isAbsorptive      = False

    ## @var _isLinear
    #  Medium is linear. Boolean value, set to False by default.
    _isLinear          = False

    ## @var _isHomogeneous
    #  Medium is homogeneous. Boolean value, set to False by default.
    _isHomogeneous     = False

    ## @var _isAxisymmteric
    #  Medium is axisymmetric. Boolean value, set to False by default.
    _isAxisymmetric    = False

    ## @var _isElastic
    #  Medium is elastic. Boolean value, set to False by default.
    _isElastic         = False

    ## @var _inputFilePath
    #  Path to input planning file.
    _inputFilePath    = None

    ## @var _sonications
    #  Number of sonications
    _sonications      = None

    ## @var _dimensions
    #  List of X, Y and Z dimensions
    _dimensions       = []  # x, y, z

    ## @var _timeSteps
    #  Number of simulation time steps.
    _timeSteps        = 0

    ## @var _memoryEstimation
    #  Memory estimation in kB.
    _memoryEstimation = 0.0

    ## @var _outputFileSize
    #  Estimation of the output file size in kB.
    _outputFileSize   = 0.0

    ## @var _workflowEnumObject
    #  Name of the workflow as the SimulationChains enum class.
    #  This is used to create the particular Dependency Graph class.
    _workflowEnumObject     = None

    ## @var _workflowName
    #  Human readable workflow name (lowercase key in SimulationChains).
    _workflowName           = None

    ## @var _userProgramParameters
    #  User defined program parameters
    _userProgramParameters = None

    ## MediumParameters subclasses factory. This is a static method.
    #  @param   [in]  inputFilePath   (*string*) - Path to the input file.
    #  @rtype   MediumParameters class | None
    #  @return  None if failure. Instantiated class if success.
    #  @throw   Exception   If the new class could not be instantiated or the class name is not in available subclasses.
    @staticmethod
    def factory(inputFilePath):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            _, fileExt = os.path.splitext(inputFilePath)
            if fileExt is None or fileExt not in MediumParameters.FileExtension.getValuesList():
                raise MediumParameters.MediumParameterException(MediumParameters.Errors.EXT_ERR.value % fileExt)

            fileTypeRepr = None

            # test on the file extension (.??) - HDF5, Matlab, ...
            if inputFilePath.endswith(MediumParameters.FileExtension.HDF5.value):
                # Test whether it is a mock HDF5 file
                # Hardcoded name for the mock file
                mockFileName = 'mock-treatment-plan.h5'
                if os.path.basename(inputFilePath) == mockFileName:
                    fileTypeRepr = 'mock'
                else:
                    # Open the HDF5 file and read its header
                    with h5py.File(inputFilePath, 'r') as fileHandler:
                        fileType = fileHandler.attrs[MediumParameters.Nomenclature.HDF5_WORKFLOWTYPE.value]
                        # A bug in reading string. Without decoding, got attribute is b'attr_name' instead of 'attr_name'.
                        # https://github.com/h5py/h5py/issues/379
                        # https://github.com/h5py/h5py/pull/871
                        fileType     = fileType.decode(MediumParameters.Nomenclature.UTF8.value)
                        fileTypeRepr = MediumParameters.InputType[fileType.upper()].value

            subClasses = MediumParameters.__subclasses__()  # List all subclasses of this class

            for sub in subClasses:  # Check the required class name with subclasses
                if fileTypeRepr in str(sub):
                    return(sub(fileTypeRepr, inputFilePath))  # Instantiate a new class and return it
            raise MediumParameters.MediumParameterException(MediumParameters.Errors.WORKFLOW_ERR.value)
        except OSError as e:
            MediumParameters.logger.error(str(e))
            raise MediumParameters.MediumParameterException(MediumParameters.Errors.FILE_ERR.value)
        except Exception as e:
            print(str(e))
            MediumParameters.logger.error(str(e))
            raise MediumParameters.MediumParameterException(MediumParameters.Errors.INPUT_ERR.value)


    ## Parses the input planning file. This method is meant to be overridden (it is an abstract method).
    #  @param       self                    The object pointer.
    @abstractmethod
    def __call__(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

# ====================================== Definition of Getters and Setters =============================================

    ## Getter of the workflow name (see definition in common.py, SimulationChains enum class).
    #  @param   self The object pointer.
    #  @rtype   Enum class object
    #  @return  Enum class object that corresponds to the particular workflow.
    @property
    def workflowEnumObject(self):
        return(self._workflowEnumObject)

    ## Setter of the workflow identifier (see definition in common.py, SimulationChains enum class).
    #  Calls workflowName setter internally.
    #  @param       self             The object pointer.
    #  @param [in]  workflowEnumObj  (*object*) - SimulationChains object.
    @workflowEnumObject.setter
    def workflowEnumObject(self, workflowEnumObj):
        self._workflowEnumObject = workflowEnumObj
        self.workflowName        = workflowEnumObj

    ## Getter of the workflow name (human readable string, lowercase).
    #  @param   self The object pointer.
    #  @rtype   Enum class object
    #  @return  Enum class object that corresponds to the particular workflow.
    @property
    def workflowName(self):
        return(self._workflowName)

    ## Setter of the workflow name (human readable string, lowercase).
    #  @param       self             The object pointer.
    #  @param [in]  workflowEnumObj  (*object*) - SimulationChains object.
    @workflowName.setter
    def workflowName(self, workflowEnumObj):
        self._workflowName = workflowEnumObj.name.lower()

    ## Getter of the input type.
    #  @param   self The object pointer.
    #  @rtype   InputType Enum object
    #  @return  InputType Enum object.
    @property
    def inputType(self):
        return(self._inputType)

    ## Setter of the input type.
    #  @param       self      The object pointer.
    #  @param [in]  type      (*string*) -  A type defined in _fileTypes variable.
    @inputType.setter
    def inputType(self, type):
        self._inputType = self.InputType(type.lower()) # get by value

    ## Getter of the input file path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Path to the input file.
    @property
    def inputFilePath(self):
        return(self._inputFilePath)

    ## Setter of the path to the input file.
    #  @param       self      The object pointer.
    #  @param [in]  path      (*string*) - Path to the file.
    @inputFilePath.setter
    def inputFilePath(self, path):
        self._inputFilePath = path

    ## Getter of the number of sonications.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Number of sonications.
    @property
    def sonications(self):
        return(self._sonications)

    ## Setter of the number of sonications.
    #  @param       self        The object pointer.
    #  @param [in]  sonications (*list*) - Number of sonications.
    @sonications.setter
    def sonications(self, sonications):
        self._sonications = sonications

    ## Getter of dimension sizes (grid points) ordered as X, Y, Z.
    #  @param   self The object pointer.
    #  @rtype   list
    #  @return  List of dimension sizes (grid points).
    @property
    def dimensions(self):
        return(self._dimensions)

    ## Setter of dimension sizes (grid points).
    #  @param       self      The object pointer.
    #  @param [in]  dimensions (*list*) - List of ints X, Y, Z.
    @dimensions.setter
    def dimensions(self, dimensions):
        self._dimensions = dimensions

    ## Getter of a number of simulation time steps.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Number of time steps.
    @property
    def timeSteps(self):
        return(self._timeSteps)

    ## Setter of simulation time steps.
    #  @param       self      The object pointer.
    #  @param [in]  timeSteps (*int*) - Number of time steps.
    @timeSteps.setter
    def timeSteps(self, timeSteps):
        self._timeSteps = timeSteps

    ## Getter of an estimated amount of memory in kB.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Memory estimation in kB.
    @property
    def memoryEstimation(self):
        return(self._memoryEstimation)

    ## Setter of the memory estimation.
    #  @param       self      The object pointer.
    #  @param [in]  kB (*float*) - Memory estimation in kB.
    @memoryEstimation.setter
    def memoryEstimation(self, kB):
        self._memoryEstimation = kB

    ## Getter of an estimated output file size in kB.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Estimated output file size in kB.
    @property
    def outputFileSize(self):
        return(self._outputFileSize)

    ## Setter of the output file size in kB.
    #  @param       self      The object pointer.
    #  @param [in]  kB        (*float*) - Estimated file size in kB.
    @outputFileSize.setter
    def outputFileSize(self, kB):
        self._outputFileSize = kB

    ## Getter of a flag map consisting of those variables in this order:
    #  isAbsorptive, isLinear, isHomogeneous, isAxisymmetric, isElastic
    #  @rtype   tuple
    #  @return  Tuple of boolean flags.
    @property
    def flags(self):
        return(self._isAbsorptive, self._isLinear, self._isHomogeneous, self._isAxisymmetric, self._isElastic)

    ## Getter of the isAbsorptive flag.
    #  @rtype   boolean
    #  @return  True if the medium is absorptive, False otherwise.
    @property
    def isAbsorptive(self):
        return(self._isAbsorptive)

    ## Setter of the isAbsorptive flag.
    #  @param       self      The object pointer.
    #  @param [in]  bState    (*boolean*) - True if the medium is absorptive, otherwise False.
    @isAbsorptive.setter
    def isAbsorptive(self, bState):
        self._isAbsorptive = bState

    ## Getter of the isLinear flag.
    #  @rtype   boolean
    #  @return  True if the medium is linear, False otherwise.
    @property
    def isLinear(self):
        return(self._isLinear)

    ## Setter of the isLinear flag.
    #  @param       self      The object pointer.
    #  @param [in]  bState    (*boolean*) - True if the medium is linear, otherwise False.
    @isLinear.setter
    def isLinear(self, bState):
        self._isLinear = bState

    ## Getter of the isHomogeneous flag.
    #  @rtype   boolean
    #  @return  True if the medium is homogeneous, False otherwise.
    @property
    def isHomogeneous(self):
        return(self._isHomogeneous)

    ## Setter of the isLinear flag.
    #  @param       self      The object pointer.
    #  @param [in]  bState    (*boolean*) - True if the medium is homogeneous, otherwise False.
    @isHomogeneous.setter
    def isHomogeneous(self, bState):
        self._isHomogeneous = bState

    ## Getter of the isAxisymmetric flag.
    #  @rtype   boolean
    #  @return  True if the medium is axisymmetric, False otherwise.
    @property
    def isAxisymmetric(self):
        return(self._isAxisymmetric)

    ## Setter of the isAxisymmetric flag.
    #  @param       self      The object pointer.
    #  @param [in]  bState    (*boolean*) - True if the medium is axisymmetric, otherwise False.
    @isAxisymmetric.setter
    def isAxisymmetric(self, bState):
        self._isAxisymmetric = bState

    ## Getter of the isElastic flag.
    #  @rtype   boolean
    #  @return  True if the medium is elastic, False otherwise.
    @property
    def isElastic(self):
        return(self._isElastic)

    ## Setter of the isElastic flag.
    #  @param       self      The object pointer.
    #  @param [in]  bState    (*boolean*) - True if the medium is elastic, otherwise False.
    @isElastic.setter
    def isElastic(self, bState):
        self._isElastic = bState

    ## Getter of the userProgramParameters variable.
    #  @rtype   string | None
    #  @return  Program parameters as a string or None if parameters not specified.
    @property
    def userProgramParameters(self):
        return(self._userProgramParameters)

    ## Setter of the userProgramParameters variable.
    #  @param       self        The object pointer.
    #  @param [in]  parameters  (*string*) - Program parameters string.
    @userProgramParameters.setter
    def userProgramParameters(self, parameters):
        self._userProgramParameters = parameters