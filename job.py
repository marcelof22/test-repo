#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         job.py
#
# @author       Marta Jaros \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Job Class. It represents a task in a task graph on a remote machine and defines its run 
#               configuration.
#              
# @version      1.3
#
# @date         07 November  2017 (created) \n
#               12 September 2023 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from   common import * # Enumerations
import os
import logging
from math import ceil

import database.models as db
import database.views as dbv

# ----------------------------------------------------------------------------------------------------------------------
# =============================================== The Job Class ========================================================
# ----------------------------------------------------------------------------------------------------------------------

## The Job class.
#
#  Represents a task in a task and dependency graph. The Job instance serves as a template for a job script creation.
#  It contains information and dependencies, inputs and an output, executable name, etc.
class Job:
    
    ## A class variable
    #  Holds names used in the execution details
    _execDetailsNames = ExecDetails.toTuple()
    
    ## Init function of the Job class.
    #
    #  @param       self            The object pointer.
    #  @param [in]  simPhaseName    (*common.ProgType enumeration*) - Simulation phase name (depends on the particular  
    #                               simulation chain).
    #  @param [in]  predecessor     (*list* | *Job object* | *None*) - The pointer to the preceding Job object or a list 
    #                               of Job objects.
    #  @param [in]  output          (*string*) - The output file name.
    #  @param [in]  inputs          (*string* | *list*) - The input file name or a list of file names.
    def __init__(self, simPhaseName, predecessor = None, output = None, inputs = None):
        self._predecessor       = predecessor
        self._successor         = None
        self._simPhaseName      = simPhaseName
        self._program           = None
        self._status            = JobStatus.NEW
        self._databaseId        = None
        self._pbsJobId          = None
        self._inputs            = inputs
        self._output            = output   
        self._logPrefix         = str(simPhaseName.name)
        self._logFileName       = None
        self._errFileName       = None
        self._fileName          = None
        self._reservedCoreHours = 0.0
        self._execDetails       = {}
        
        # Init dictionary fields
        for name in self._execDetailsNames:
            self._execDetails[name] = None

        ## Logger handler
        self.logger = logging.getLogger(__name__)
            
    ## @var _predecessor 
    #  The pointer to the preceding Job object or a list of Job objects.  
    
    ## @var _successor
    #  The pointer to the succeeding Job object or a list of Job objects.  
    
    ## @var _simPhaseName
    #  Simulation phase name (depends on the particular simulation chain).
    
    ## @var _program
    #  A reference to the Run database object.
    
    ## @var _status
    #  A Job object status (NEW, QUEUED).
    #  Consider the removal of this property.
    
    ## @var _databaseId
    #  ID of a database record.
          
    ## @var _pbsJobId
    #  Remote ID of a job scheduled on the computational machine.
    
    ## @var _inputs
    #  The input file name (string) or names (list of strings).
    
    ## @var _output
    #  The output file name (string).
    
    ## @var _logPrefix
    #  Derived from the simulation phase name and used for a logging.
       
    ## @var _logFileName
    #  (Progress) Logging file name.

    ## @var _errFileName
    #  Error output file name.
    
    ## @var _fileName
    #  Job script file name.
    
    ## @var _execDetails
    #  Job execution details such as number of nodes, cores, wall-time and so on.
    
    ## @var _reservedCoreHours
    #  Reserved core hours for the job.
    
    
# --------------------------------------------- Define getters and setters ---------------------------------------------     
 
    ## Getter of the phase name.
    #  Phase name defines the code type.
    #  @param   self The object pointer.
    #  @rtype   ProgType enumeration class
    #  @return  Code type (simulation name). 
    #  @see     common.py 
    @property
    def phaseName(self):
        return(self._simPhaseName)
     
    ## Getter of the submission script file name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  File name.
    @property
    def fileName(self):
        return(self._fileName)
        
    ## Setter of the submission script file name.
    #  @param       self      The object pointer.
    #  @param [in]  fileName (*string*) - Job script file name.
    @fileName.setter
    def fileName(self, fileName):
        self._fileName = fileName
    
    ## Getter of predecessor object.  
    #  @param   self The object pointer.
    #  @rtype   The Job class instance
    #  @return  Preceding Job object.
    @property    
    def predecessor(self):
        return(self._predecessor)
       
    ## Setter of predecessor object. 
    #  @param       self          The object pointer.  
    #  @param [in]  predecessor   (*The Job class instance*) - Job's predecessor in the dependency graph.    
    @predecessor.setter    
    def predecessor(self, predecessor):
        self._predecessor = predecessor

    ## Getter of successor object.   
    #  @param   self The object pointer.
    #  @rtype   The Job class instance
    #  @return  Successor Job object.
    @property    
    def successor(self):
        return(self._successor)
     
    ## Setter of successor object.
    #  If successor was not None, the successor object is changed to list and a new successor is appended to this list.
    #  @param       self      The object pointer.
    #  @param [in]  successor (*The Job class instance*) - Job's successor in the dependency graph.  
    @successor.setter
    def successor(self, successor):
        if self._successor is None:
            self._successor = successor
        else: # list of successors
            tmp = [self._successor]
            if isinstance(successor, list):
                tmp.append(successor)
            else:
                tmp.extend(successor)
            self._successor = tmp
    
    ## Getter of the program.       
    #  @param   self The object pointer.
    #  @rtype   BaseModel - The Run database model
    #  @return  Remote run configuration details (binary and execution details).
    @property    
    def program(self):
        ## Get program for this phase.
        return(self._program)
     
    ## Setter of the program.     
    #  @param       self  The object pointer.
    #  @param [in]  runId (*BaseModel*) - Pointer to the database Run model.
    @program.setter    
    def program(self, runId):
        ## Set the program with parametres for the simulation phase.
        self._program = runId
    
    ## Getter of the job's status.   
    #  @param   self The object pointer.
    #  @rtype   The JobStatus enumeration class
    #  @return  Job's status name.
    #  @see     common.py
    @property    
    def status(self):
        ## Get job's status
        return(self._status)
    
    ## Setter of the job's status. 
    #  @param       self      The object pointer.
    #  @param [in]  status    (*The JobStatus enumeration class*) - Status. 
    #  @see   common.py
    @status.setter    
    def status(self, status):
        ## Set job's status
        self._status = status
        
    ## Getter of the Job record id.   
    #  @param   self The object pointer.
    #  @rtype   int | BaseModel
    #  @return  Database Job instance or its database ID.
    @property    
    def databaseID(self):
        ## Get job's record
        return(self._databaseId)
    
    ## Setter of the job record id. 
    #  @param       self          The object pointer.
    #  @param [in]  databaseId    (*int* | *BaseModel*) - Databas Job instance or its database ID. 
    @databaseID.setter    
    def databaseID(self, databaseId):
        ## Set job's databaseId
        self._databaseId = databaseId

    ## Getter of the job ID (from the scheduller, e.g., PBS).
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Job submission identifier.
    @property    
    def jobID(self):
        return(self._pbsJobId)
    
    ## Setter of the job ID (from the scheduller, e.g., PBS).   
    #  @param       self  The object pointer.
    #  @param [in]  id    (*string*) - ID taken from the remote batch scheduler.
    @jobID.setter    
    def jobID(self, id):
        self._pbsJobId = id
     
    ## Getter of the input file name(s).
    #  @param   self The object pointer.
    #  @rtype   string | list of strings and lists | None
    #  @return  List of input file names.
    @property    
    def inputs(self):
        return(self._inputs)
    
    ## Getter of the output file name.    
    #  @param   self The object pointer.
    #  @rtype   string | list of strings and lists | None
    #  @return  Output file name.
    @property    
    def output(self):
        return(self._output)
    
    ## Getter of the prefix name for logging.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Logging prefix (for generating file names).
    @property    
    def logPrefix(self):
        return(self._logPrefix)
        
    ## Getter of the (progress) logging file name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Logging file name.
    @property    
    def logFileName(self):
        return(self._logFileName)
        
    ## Setter of file name for logging.
    #  @param       self          The object pointer.
    #  @param [in]  logFileName   (*string*) - Progress logging file name.
    @logFileName.setter    
    def logFileName(self, logFileName):
        self._logFileName = logFileName

    ## Getter of the error output file name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Error output file name.
    @property
    def errFileName(self):
        return (self._errFileName)

    ## Setter of the name of the file for error output.
    #  @param       self          The object pointer.
    #  @param [in]  fileName      (*string*) - Error output file name.
    @errFileName.setter
    def errFileName(self, fileName):
        self._errFileName = fileName

    ## Getter of the job execution details.
    #  @param   self The object pointer.
    #  @rtype   dictionary
    #  @return  Execution details (queue name, number of nodes, ...).
    @property
    def execDetails(self):
        return(self._execDetails)

    ## Getter of the reserved core hours on the chosen remote computational machine.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Number of reserved (blocked) core hours for this job.
    @property
    def reservedCoreHours(self):
        return(self._reservedCoreHours)


    ## Selects appropriate execution configuration for the job. The selection depends on the job phase, chosen 
    #  computation machine and available codes.
    #  Sets _program, _reservedCorehours and _execDetails variables.
    #  @param         self              The object pointer.
    #  @param   [in]  allocation        (*BaseModel*) - Pointer to the Allocation table.
    #  @param   [in]  hpc               (*BaseModel*) - Pointer to the HPC table.
    #  @param   [in]  mediumParameters  (*MediumParameters*) - Instance of MediumParameters class.
    #  @param   [in]  constraints       (*None* | string) - Job execution constraints.
    #  @todo    Constraints are not implemented.
    #  @throw   peewee.DoesNotExist Database model could not be retrieved.
    #  @throw   Exception 
    def selectExecConfiguration(self, allocation, hpc, mediumParameters, constraints = None):
        try:
            # TODO Get a queue
            # TODO select a configuration
            # TODO select a code
            # TODO count reserved core-hours (time * number of nodes * factor)
            # This is temporary!!!
            codeType     = db.CodeType.get(db.CodeType.name == self.phaseName.name)
            domainSize = mediumParameters.dimensions[0]*mediumParameters.dimensions[1]*mediumParameters.dimensions[2]
            if self.phaseName == ProgType.ABERRATION_CORRECTION_SIMULATION or \
                self.phaseName == ProgType.FORWARD_PLANNING_SIMULATION:
                # (1) Select a queue based on domain size (required memory)
                queueName = None
                if domainSize <= 512 * 512 * 512 and hpc.name == 'barbora':
                    # use GPU
                    queueName = 'qgpu'
                elif domainSize <= 700*700*700 and hpc.name == 'karolina':
                    # use GPU
                    queueName = 'qgpu'
                    self._execDetails[ExecDetails.GPUS.name] = 1
                elif domainSize <= 1024*1024*1024 and domainSize >  512 * 512 * 512 and hpc.name == 'barbora': # use CPU
                    queueName = 'qcpu'
                elif domainSize <= 1024 * 1024 * 1024 and domainSize > 700 * 700 * 700 and hpc.name == 'karolina':
                    queueName = 'qcpu'
                else:
                    queueName = 'qcpu_long'
                hpcQueue = dbv.HpcQueueView.get(dbv.HpcQueueView.hpc_id == hpc,
                                                dbv.HpcQueueView.queue_name == queueName,
                                                dbv.HpcQueueView.code_type_id == codeType)
                self._execDetails[ExecDetails.CPUS.name]  = hpcQueue.ncpus
                self._execDetails[ExecDetails.QUEUE.name] = hpcQueue.queue_name
                # There may be multiple implementations for each code type
                implementations = db.Task.select().where(db.Task.code_type == codeType,
                                                         db.Task.hpc == hpc)
                implementations = list(implementations)
                implementationsIterator = iter(implementations)
                implementation = next(implementationsIterator, None)
                while self.program is None and implementation is not None:
                    try:
                        selectedCode = db.AllowedCode.get(
                            db.AllowedCode.hpc == hpc,
                            db.AllowedCode.hpc_queue == hpcQueue.queue_id,
                            db.AllowedCode.implementation_details == implementation.implementation_details)

                        # Get pointer to the Run table
                        self.program = db.Run.get(db.Run.implementation_details == selectedCode.implementation_details,
                                                  db.Run.hpc == hpc, db.Run.queue == hpcQueue.queue_id)
                    except:
                        implementation = next(implementationsIterator, None)
                # (2) Set wallclock
                estimatedExecutionTime = hpcQueue.max_wall_clock
                # Time per step [ms] * number of steps
                if isinstance(mediumParameters.getTimeSteps(self.phaseName), int):
                    steps = mediumParameters.getTimeSteps(self.phaseName)
                else:
                    steps = max(mediumParameters.getTimeSteps(self.phaseName))
                if domainSize <= 256 * 256 * 256:
                    estimatedExecutionTime = 11 * steps
                    #estimatedExecutionTime = 100 * steps
                    estimatedExecutionTime = estimatedExecutionTime / 1000 / 60 # ms -> s -> min
                    estimatedExecutionTime = ceil(estimatedExecutionTime + estimatedExecutionTime * 0.1) # + 30% safety cap
                elif domainSize <= 384 * 384 * 384 and domainSize > 256 * 256 * 256:
                    estimatedExecutionTime = 36 * steps
                    #estimatedExecutionTime = 100 * steps
                    estimatedExecutionTime = estimatedExecutionTime / 1000 / 60  # ms -> s -> min
                    estimatedExecutionTime = ceil(estimatedExecutionTime + estimatedExecutionTime * 0.1)  # + 30% safety cap
                elif domainSize <= 512 * 512 * 512 and domainSize > 384 * 384 * 384:
                    estimatedExecutionTime = 108 * steps
                    estimatedExecutionTime = estimatedExecutionTime / 1000 / 60  # ms -> s -> min
                    estimatedExecutionTime = ceil(estimatedExecutionTime + estimatedExecutionTime * 0.1)  # + 30% safety cap
                elif domainSize <= 768 * 768 * 768 and domainSize > 512 * 512 * 512:
                    estimatedExecutionTime = 1800 * steps
                    estimatedExecutionTime = estimatedExecutionTime / 1000 / 60  # ms -> s -> min
                    estimatedExecutionTime = ceil(estimatedExecutionTime + estimatedExecutionTime * 0.1)  # + 30% safety cap
                estimatedExecutionTime = hpcQueue.max_wall_clock / 2 # DIRTY HACK
                if estimatedExecutionTime <= 1.0: # less than a minute?
                    estimatedExecutionTime = 5
                if estimatedExecutionTime > hpcQueue.max_wall_clock:
                    estimatedExecutionTime = hpcQueue.max_wall_clock # hopefully only a bad guess
            elif self.phaseName == ProgType.THERMAL_SIM:
                hpcQueue = dbv.HpcQueueView.get(dbv.HpcQueueView.hpc_id == hpc, dbv.HpcQueueView.queue_name == 'qgpu', dbv.HpcQueueView.code_type_id == codeType) # qgpu
                self._execDetails[ExecDetails.CPUS.name] = hpcQueue.ncpus
                self._execDetails[ExecDetails.QUEUE.name] = hpcQueue.queue_name
                self._execDetails[ExecDetails.GPUS.name] = 1
                implementations = db.Task.select().where(db.Task.code_type == codeType, db.Task.hpc == hpc)
                implementations = list(implementations)
                implementationsIterator = iter(implementations)
                implementation = next(implementationsIterator, None)
                while self.program is None and implementation is not None:
                    try:
                        selectedCode = db.AllowedCode.get(
                            db.AllowedCode.hpc == hpc,
                            db.AllowedCode.hpc_queue == hpcQueue.queue_id,
                            db.AllowedCode.implementation_details == implementation.implementation_details)

                        # Get pointer to the Run table
                        self.program = db.Run.get(db.Run.implementation_details == selectedCode.implementation_details,
                                                  db.Run.hpc == hpc, db.Run.queue == hpcQueue.queue_id)
                    except:
                        implementation = next(implementationsIterator, None)
                estimatedExecutionTime = 6*60

            else:
                # There may be multiple implementations for each code type
                implementations         = db.Task.select().where(db.Task.code_type == codeType,
                                                                 db.Task.hpc       == hpc)
                implementations         = list(implementations)
                implementationsIterator = iter(implementations)
                implementation          = next(implementationsIterator, None)

                hpcQueue     = None
                self.program = None
                while self.program is None and implementation is not None:
                    try:
                        # Just get the queue id
                        hpcQueue     = dbv.HpcQueueView.get(dbv.HpcQueueView.hpc_id       == hpc,
                                                            dbv.HpcQueueView.queue_name   == 'qcpu')
                        hpcQueueId   = hpcQueue.queue_id
                        self._execDetails[ExecDetails.CPUS.name]  = hpcQueue.ncpus
                        self._execDetails[ExecDetails.QUEUE.name] = hpcQueue.queue_name

                        selectedCode = db.AllowedCode.get(
                            db.AllowedCode.hpc                    == hpc,
                            db.AllowedCode.hpc_queue              == hpcQueueId,
                            db.AllowedCode.implementation_details == implementation.implementation_details)

                        # Get pointer to the Run table
                        self.program = db.Run.get(db.Run.implementation_details == selectedCode.implementation_details,
                                                  db.Run.hpc == hpc, db.Run.queue == hpcQueueId)
                    except:
                        implementation = next(implementationsIterator, None)
                if self.phaseName == ProgType.THERMAL_SIM:
                    estimatedExecutionTime = 6*60
                else:
                     estimatedExecutionTime = 480.0 if hpc.name == 'karolina' else 360.0
                # end else

            if self.program is None:
                raise Exception("Program was not selected for %s." % (self.phaseName.name))

            self._execDetails[ExecDetails.WALLTIME.name] = estimatedExecutionTime
            self._execDetails[ExecDetails.NODES.name]    = 1 # only omp codes are executed
            self._execDetails[ExecDetails.OUTPUT.name]   = "out-log.txt"
            self._calculateReservedCoreHours(hpc)

        except Exception as e:
            self.logger.error("Error selecting binary for Allocation (%d) and HPC (%d)." % (allocation.id, hpc.id))
            self.logger.debug(str(e))
            raise    
    
    ## Calculates the number of reserved core hours by the job as time * number of nodes * queue cost factor.
    #  It sets the _reservedCoreHours variable.
    #  @param           self          The object pointer.
    #  @param   [in]    hpc           (*BaseModel*) - Pointer to the HPC table.
    #  @throw   peewee.DoesNotExist   Database model could not be retrieved.
    #  @throw   Exception 
    def _calculateReservedCoreHours(self, hpc):
        try:
            hpcQueue   = dbv.HpcQueueView.get(dbv.HpcQueueView.hpc_id       == hpc,
                                              dbv.HpcQueueView.queue_name   == self._execDetails[ExecDetails.QUEUE.name],
                                              dbv.HpcQueueView.code_type_id ==
                                               db.CodeType.get(db.CodeType.name == self.phaseName.name))

            # Walltime is in minutes -> transfer to hours
            self._reservedCoreHours = (self._execDetails[ExecDetails.WALLTIME.name] / 60) * \
                                      self._execDetails[ExecDetails.NODES.name] * \
                                      hpcQueue.cost_factor
        except Exception as e:
            self.logger.debug(str(e))
            raise
       
# -------------------------- End of the Job Class -----------------------------      
## Main function.
# just for testing
def main():
    
    j=Job(ProgType.ULTRASOUND_SIM, 2)
    print(j.phaseName)

    
    j.selectExecConfiguration(2)
    print(j.execDetails)
    print(j.program)
    print(j.reservedCoreHours)
    
    '''print(j.logPrefix)
    j.jobID = 5
    print(j.jobID)
    print(ProgType.getCmd(ProgType.KWAVE_OMP).getCmdLine())
    print(type(ProgType.getCmd(ProgType.KWAVE_OMP)))
    print(type(j.program))
    print(j.status)
    print(j.jobID)
    print(isinstance(j.program, (ProgType)))
    print(isinstance(ProgType.getCmd(ProgType.KWAVE_OMP), CmdLineProg))
    '''

if __name__ == '__main__':
  main()
