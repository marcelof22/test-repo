#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         common.py
#
# @author       Marta Jaros \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Definitions of enumerations and other helper functions which are used globally in the application.
#              
# @version      1.3
#
# @date         24 January   2017 (created) \n
#               10 March     2023 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================


from enum import Enum, unique

## The ProgType (program type) class.
#  Enumeration of all program types. 
#  @param [in] Enum     enum.Enum object
@unique    
class ProgType(Enum):
    ## PREPROCESSOR 
    PREPROCESSOR                        = 0
    ## ULTRASOUND_SIM 
    ULTRASOUND_SIM                      = 1
    ## MIDPROCESSOR   
    MIDPROCESSOR                        = 2
    ## THERMAL_SIM    
    THERMAL_SIM                         = 3
    ## POSTPROCESSOR
    POSTPROCESSOR                       = 4
    ## ABERRATION CORRECTION PRE-PROCESSOR
    ABERRATION_CORRECTION_PREPROCESSOR  = 5
    ## ABERRATION CORRECTION SIMULATION
    ABERRATION_CORRECTION_SIMULATION    = 6
    ## ABERRATION CORRECTION POST-PROCESSOR
    ABERRATION_CORRECTION_POSTPROCESSOR = 7
    ## FORWARD PLANNING PRE-PROCESSOR
    FORWARD_PLANNING_PREPROCESSOR       = 8
    ## FORWARD PLANNING SIMULATION
    FORWARD_PLANNING_SIMULATION         = 9
    ## FORWARD PLANNING POST-PROCESSOR
    FORWARD_PLANNING_POSTPROCESSOR      = 10
    ## CLEANING PHASE (temporary or additional files removal)
    CLEANING                            = 11

## The Simulation Chains class.
#  Enumeration of all supported simulation chains.
#  @param [in] Enum     enum.Enum object
@unique
class SimulationChains(Enum):
    ## HIFU (High Intensity Focused Ultrasound) simulation chain.
    HIFU                = 0
    ## A chain consisting of only one US (k-Wave) simulation.
    KWAVE0              = 1
    ## Small chain consisting of a preprocessing layer and a US (k-Wave) simulation.
    KWAVE1              = 2
    ## Small chain consisting of multiple preprocessing layers, US (k-Wave) simulations and a postprocessing layer.
    KWAVE2              = 3
    ## The neurostimulation workflow.
    NEUROSTIM           = 4
    ## A mock workflow, for testing and debugging
    MOCK                = 5

    
    ## Converts item's name into the capitalized string (NAME -> Name).
    #  @param   self The Object pointer.
    #  @rtype   string
    #  @return  Item's capitalized name.
    def __str__(self):
        return(self.name.capitalize())
        
    ## Get the enumeration object (item) with sought name 'seekName'.
    #  @param   [in]  seekName    (*string*) - Simulation chain name being sought in the enumeration.
    #  @rtype   Enumeration object
    #  @return  Enumeration item as a pair of name and its number.
    #  @throw ValueError Is thrown if the sought name is not found in the enumeration.
    @staticmethod
    def get(seekName):
        try:
            seekName = seekName.upper()
            return(SimulationChains[seekName])
        except Exception:    
            raise ValueError
            
## The License Status class.
#  Enumeration of license statuses.
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?   
@unique
class LicenseStatus(Enum):
    ## VALID license.
    VALID   = 0
    ## INVALID license.
    INVALID = 1
    ## EXPIRED license.
    EXPIRED = 2

## The Server Status class.
#  Enumeration of server request states and their codes.     
#  @param [in] Enum     enum.Enum object
@unique
class ServerStatus(Enum):
    ## OK (200) server status.
    OK                  = 200
    ## CREATED (201) server status.
    CREATED             = 201
    ## ACCEPTED (202) server status.
    ACCEPTED            = 202
    ## BAD REQUEST (400) server status.
    BAD_REQUEST         = 400
    ## UNAUTHORIZED (401) server status.
    UNAUTHORIZED        = 401
    ## FORBIDDEN (403) server status.
    FORBIDDEN           = 403
    ## NOT FOUND (404) server status.
    NOT_FOUND           = 404
    ## METHOD NOT ALLOWED (405) server status.
    METHOD_NOT_ALLOWED  = 405
    ## NOT ACCEPTABLE (406) server status.
    NOT_ACCEPTABLE      = 406
    ## CONFLICT (409) server status.
    CONFLICT            = 409

## The User-Group States class.
#  Enumeration of a user and a group states.
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?      
@unique
class UserGroupStates(Enum):
    ## ACTIVE user or group.
    ACTIVE        = 0
    ## INACTIVE user or group.
    INACTIVE      = 1
    ## BLOCKED user or group.
    BLOCKED       = 2

## The HPC States class.
#  Enumeration of remote machine states.
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?       
@unique
class HpcStates(Enum):
    ## RUNNING status.
    #  Remote machine is accesible and running.
    RUNNING    = 0
    ## DOWN status.
    #  Remote machine is temporarily not accesible.
    DOWN       = 1    
    ## ELIMINATED status.
    #  Remote machine is eliminated.
    ELIMINATED = 2    

## The Allocation States class.
#  Enumeration of allocation states.
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?       
@unique
class AllocationStates(Enum):
    ## ACTIVE status.
    #  Allocation can be active although no hours remain.    
    ACTIVE    = 0
    ## EXPIRED status.
    EXPIRED   = 1    
    ## CANCELLED status.        
    CANCELLED = 2
    ## BLOCKED status.  
    #  Allocation may be blocked although not expired.     
    BLOCKED   = 3

## The Job States class.
#  Enumeration of job states.
#  Job statuses: QUEUED, RUNNING, HOLD, ERROR, DELETED, COMPLETE, FAILED, TRANSFERRED.
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?       
@unique
class JobStatus(Enum): 
    ## NEW status.    
    #  Job object created and being processed (database record is not created and a jobscript not submitted yet).
    NEW          = 0 
    ## QUEUED status.              
    #  Job is queued on the remote machine
    QUEUED       = 1 
    ## RUNNING status. 
    #  Job is being calculated
    RUNNING      = 2 
    ## COMPLETE status. 
    #  Job has finished the calculation
    COMPLETE     = 3 
    ## HOLD status. 
    #  Dependant jobs are held
    HOLD         = 4 
    ## DELETED status. 
    #  TP and its jobs are deleted (by a user)
    DELETED      = 5 
    ## ERROR status. 
    #  Job in error state
    ERROR        = 6 
    ## FAILED status. 
    #  Error job has been restarted
    FAILED       = 7
    ## TRANSFERRED status.
    #  Job is being transferred (internal action on the remote machine)
    TRANSFERRED  = 8
    ## TO_SUBMIT status.
    #  Due to the HPC limits, this task was not executed on remote. The job script was created and transferred
    #  remote, but the job was not submitted.
    TO_SUBMIT    = 9

## The Treatment Plan States class.
#  Enumeration of treatment plan states.
#  Treatment plan statuses: NEW, RUNNING, COMPLETE (result files have not been downloaded yet), DELETED (by user),
#  ERROR, CLOSED (result files downloaded), TO_DELETE, PROCESSING
#  @param [in] Enum     enum.Enum object
#  @todo: next version - load it directly from database?       
@unique
class TPStatus(Enum):
    ## NEW status.
    #  TP is just created     
    NEW          = 0 
    ## RUNNING status.
    # TP is being calculated on the remote    
    RUNNING      = 1 
    ## COMPLETE status.
    # TP has finished the calculation
    COMPLETE     = 2 
    ## DELETED status.
    # TP and its jobs are deleted (by a user)
    DELETED      = 3 
    ## ERROR status.
    # TP in error state
    ERROR        = 4 
    ## CLOSED status.
    # TP is completed, result file downloaded on the k-Dispatch disk but not downloaded by a user
    CLOSED       = 5 
    ## TO DELETE status.
    # TP and its jobs are to be deleted (by a user)	
    TO_DELETE    = 6 
    ## PROCESSING status.
    # TP is being processed by Dispatch and transfer module (as a new TP).
    PROCESSING   = 7
    ## PARTIALLY_SUBMITTED status.
    #  Some of the TP's jobs were submitted (are being calculated or held in queues) and some of the jobs wait
    #  for a submission (this may happen due to HPC job limits).
    PARTIALLY_SUBMITTED = 8
    ## FINALIZED
    #  TP is completed on remote and the result file is successfully downloaded to local disk
    FINALIZED    = 9
    
## The File Types class.
#  Enumeration of possible file types a job may use.
#  File types: INPUT, OUTPUT, LOG (progress logging), SSCRIPT (submission script), ERR   
#  @param [in] Enum     enum.Enum object
@unique
class FileTypes(Enum):
    ## INPUT file type.
    INPUT   = 0
    ## OUTPUT file type.
    OUTPUT  = 1
    ## ERR (error) file type.
    ERR     = 2
    ## LOG file type.
    LOG     = 3
    ## SSCRIPT (submission script) file type.
    SSCRIPT = 4
    

## The Execution Details (ExecDetails) enumeration class.
#  These names are used by jobs in submission scripts generation.
#  @param [in] Enum     enum.Enum object
@unique
class ExecDetails(Enum):
    ## @var QUEUE
    #  Queue name.
    QUEUE    = 0
    ## @var NODES
    #  Number of nodes.
    NODES    = 1
    ## @var CPUS
    #  Number of CPUs.
    CPUS     = 2
    ## @var MPI
    #  MPI settings.
    MPI      = 3
    ## @var OMP
    #  OpenMP settings.    
    OMP      = 4
    ## @var WALLTIME
    #  Maximum wall clock time.
    WALLTIME = 5
    ## @var OUTPUT   
    #  Job outputs.
    OUTPUT   = 6
    ## @var GPUS
    #  Number of vnodes, i.e., GPUs per node.
    GPUS     = 7
    
    ## Converts item's name into the string in lower case.
    #  This format is used in submission scripts templates.
    #  @param   self The Object pointer.
    #  @rtype   string
    #  @return  Item's name in lower case.
    def __str__(self):
        return(self.name.lower())
    
    ## Returns names in a tuple.
    #  @param [in] cls The class pointer.
    #  @rtype tuple
    #  @return Tuple of strings.     
    @classmethod
    def toTuple(cls):
        return(tuple(map(lambda c: c.name, cls)))
    
## Create a walltime string for a PBS script.
#
#  @param  [in] time (*float*) Walltime in minutes.
#  @rtype  string
#  @return Time in minutes converted to the walltime string suitable for PBS scripts.
def walltimeToStr(time):
    hours = int(time // 60)
    minutes = int(time % 60)
    # Get the fraction * 60 -> seconds
    seconds = int((time % 1) * 60)

    walltimeStr = "%s:%s:%s" % (hours, minutes, seconds)
    return(walltimeStr)
    
    
# Just for testing    
def main():
    print(str(ExecDetails.QUEUE))
    
if __name__ == '__main__':
    main()
