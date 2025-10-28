#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         dependencygraph/dependency_graph.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Task-Dependency Graph Class. It defines a workflow structure including execution configurations 
#               for each task.
#
# @version      1.3
#
# @date         07 November  2017 (created) \n
#               12 August    2022 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from   common import * # Enumerations
from   job import *
import database.models as db
from   remotemachine import RemoteMachine

import peewee
import os
import copy
from   abc import ABC, abstractmethod
from   datetime import datetime
from   jinja2 import Template as jinjis, StrictUndefined
from   numpy import inf, isinf
import logging
import functools
import operator

# ----------------------------------------------------------------------------------------------------------------------
# ======================================== The Task-Dependency Graph Class =============================================
# ----------------------------------------------------------------------------------------------------------------------

## The dependency graph container class.
#  Task graph determines the order of task executions. Tasks within the same level can be executed concurrently.
#  Tasks between levels have dependencies.
class DependencyGraph(ABC):
    
    ## A class variable
    createGraphPrefixString     = "_createGraph_simChain_%s"

    ## Init function of the Dependency graph.
    #  @param self The object pointer.
    def __init__(self):
# ----------------------------------------------------------------------------------------------------------------------
        ## @var _graph
        #  (Contemporary) Task graph represented as a *dictionary*.
        self._graph          = {}  # dictionary
        
        ## @var _score
        #  (Contemporary) Task graph's score containing the computational time only and its price.
        #  It is a *list of three floats* [computational time, computational time + queueing time, price]
        self._score        = [None, None, None]

        ## @var _bestGraph
        #  Task graph represented as a *dictionary* and marked as the best one.
        self._bestGraph      = {}  # dictionary        

        ## @var _bestScore
        #  Best task graph's score containing the computational time only and its price.
        #  It is a *list of three floats* [computational time, computational time + queueing time, price]
        self._bestScore    = [None, None, None]

        ## @var _bestHpcAllocation
        #  *Tuple* of the hpc and allocation used in the best graph.
        #  [0] is HPC, [1] is Allocation
        self._bestHpcAllocation = (None, None)
        
        ## @var _allocations
        #  *List of allocations* that may be used for the dependency graph remote computation.
        self._allocations    = []
        
        ## @var _tPRecord 
        #  Treatment plan database record (*pointer to the Treatment Plan model*). The dependency graph is generated
        #  within this treatment plan.
        self._tPRecord       = None

# ========================================== Getters and Setters =======================================================

    ## A logger object.
    #  @param   self The object pointer.
    @property
    @abstractmethod
    def logger(self):
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Getter of the best task graph.
    #  @param   self The object pointer.
    #  @rtype   Dictionary of lists of Job objects.
    #  @return  Best graph.
    @property
    def bestGraph(self):
        return(self._bestGraph)

    ## Setter of the best task graph.
    #  @param       self    The object pointer.
    #  @param [in]  graph   (*dictionary*) - Task graph.         
    @bestGraph.setter
    def bestGraph(self, graph):
        self._bestGraph = graph        

    ## Getter of the best score.
    #  @param   self The object pointer.
    #  @rtype   List of three floats.
    #  @return  Computational time, computational and queueing time, and price.
    @property
    def bestScore(self):
        return(self._bestScore)

    ## Setter of the best score.
    #  @param       self    The object pointer.
    #  @param [in]  score   (*list of floats*) - Computational time, computational time + queueing time, and price.
    @bestScore.setter
    def bestScore(self, score):
        self._bestScore = score
        
# ============================================ Public methods ==========================================================

    ## The call method creates the task graph. Then, for each allocation, an execution configuration is chosen
    #  and the graph is evaluated. If its evaluation is better then the best graph's evaluation, the best graph
    #  is updated. 
    #  @param           self                    The object pointer.
    #  @param [in]      simulationChainName     (*string*) - A *string* defining the simulation type.
    #  @param [in]      allocations             (*list*) - *List of Allocation objects* that may be used for the 
    #                                           dependency graph remote computation.
    #  @param [in, out] tPRecord                (*BaseModel*) - Treatment Plan record.
    #  @param [in]      mediumParameters        (*mediumparameters*) - MediumParameters object.
    #  @param [in]      args                    (*Optional*) - Arguments passed to the function (depends on the
    #                                           simulation chain).
    #  @throw           ValueError              No binaries were selected for the dependency graph.
    def __call__(self, simulationChainName, allocations, tPRecord, mediumParameters, args = None):
# ----------------------------------------------------------------------------------------------------------------------
        self._allocations = allocations
        self._tPRecord    = tPRecord

        # Create a new dependency graph
        self._create(mediumParameters, args)

        # This is the first comparison
        bFirst = True

        # Indicator there was possibly a suitable allocation but the corresponding cluster is overloaded
        overloadedAllocationFound = False

        for a in self._allocations:
            # Get all up and running HPCs for the allocation
            hpcCandidates = []
            if self._tPRecord.hpc is None:
                tmp = db.HpcAllocation.select().where(db.HpcAllocation.allocation == a)
                for i in tmp:
                    if i.hpc.hpc_state == db.HpcState.get(db.HpcState.label == HpcStates.RUNNING.name):
                        hpcCandidates.append(i.hpc)
            else:
                hpcCandidates = [self._tPRecord.hpc]

            for h in hpcCandidates:
                # Temporarily - at the end, the best hpc found is set
                self._tPRecord.hpc = h
                # Check job limits on the selected HPC
                try:
                    hpc = RemoteMachine.factory(self._tPRecord.hpc.name,
                                                self._tPRecord.planner.login,
                                                self._tPRecord)
                except Exception:
                    pass
                else:
                    submittedJobs, maxJobs = hpc.getSubmittedJobsLimits()
                    if submittedJobs < maxJobs:
                        self._chooseExecConfigurationAndEvaluate(a, h, mediumParameters) # Sets self.bestScore
                        if bFirst:
                            # First, a temporary graph is also the best graph
                            # If there is only one allocation, best graph may directly used for the job script generation
                            self.bestGraph = copy.deepcopy(self._graph)  # Deep copy, dictionaries are mutable
                            self.bestScore = copy.deepcopy(self._score)
                            self._bestHpcAllocation = (h, a)
                            bFirst = False
                        else:
                            # Evaluate the current graph
                            self._compareAndUpdate(a, h)
                    else:
                        overloadedAllocationFound = True
            
        # Set the allocation and the hpc to the treatment plan
        self._tPRecord.allocation = self._bestHpcAllocation[1]
        self._tPRecord.hpc        = self._bestHpcAllocation[0]
        
        # Clean temporary graph
        self._cleanTemporaryGraph()

        # There still could be an allocation for which the binaries exist
        if self.bestScore == [inf, inf, inf] and overloadedAllocationFound:
            self.bestScore = [None, None, None]

        # Check the score - if there are only infs, the binaries for tasks in graph were not selected -> exit
        if self.bestScore == [inf, inf, inf]:
            self._tPRecord.errorNote = "No binaries were selected."
            self._tPRecord.setStatus(JobStatus.ERROR)
            #self.logger.info("Error in treatment plan [ID %d]: no binaries were selected." % self._tPRecord.id)
            raise ValueError("No binaries were selected for treatment plan [ID %d]." % self._tPRecord.id)
        elif self.bestScore == [None, None, None]:
            self._tPRecord.errorNote = "Remote computing facility is currently overloaded."
            self._tPRecord.setStatus(JobStatus.NEW) # Try to plan it later
            raise ValueError("[TP ID: %d] Remote computing facility is currently overloaded."
                             % self._tPRecord.id)

    ## Returns the height of the task graph (number of levels).
    #  @param self  The object pointer.        
    def __len__(self):
# ----------------------------------------------------------------------------------------------------------------------
        if self._graph is None:
            return(len(self.bestGraph)) # _graph may be destroyed
        return(len(self._graph))        # _graph has the same length as _bestGraph and is generated first


    ## Dependency graph subclasses factory. This is a static method.
    #  @param   [in]  className   Name of the class to be created.
    #  @rtype   dependencygraph class | None
    #  @return  Instantiated class or None if error.
    #  @throw   ValueError   Class name was not found in available subclasses.
    #  @throw   Exception    If the new class could not be instantiated.
    @staticmethod
    def factory(className):
        try:
            subClasses = DependencyGraph.__subclasses__() # List all subclasses of this class
            
            for sub in subClasses: # Check the required class name with subclasses
                if className in str(sub):
                    return(sub()) # Instantiate a new class and return it
            raise ValueError("[Internal Error] %s not found in DependencyGraph subclasses." % className)
        except Exception:
            raise

    ## Returns the list of objects on the level of the graph.
    #  @param           self    The object pointer.
    #  @param   [in]    level   (*int*) - Level of the graph.
    #  @param   [in]    obj     (*object* | *None*) - If obj is None, the level in bestGraph is returned. To return the
    #                           level in temporary graph, obj needs to be set to *self._graph*.
    #  @rtype   list
    #  @return  Level of the task graph.
    def getLevel(self, level, obj=None):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            if obj is None:
                obj = self.bestGraph
            return (obj[level])
        except Exception:
            raise

    ## Returns the number of objects in the same level.
    #  @param           self    The object pointer.
    #  @param   [in]    level   (*int*) - Level of the graph.
    #  @param   [in]    obj     (*object* | *None*) - If obj is None, the level in bestGraph is returned. To return the
    #                           level in temporary graph, obj needs to be set to *self._graph*.
    #  @rtype   int
    #  @return  Number of objects in the level of the task graph.
    #  @throw   Exception Level from the dictionary object could to be retrieved.
    def itemsInLevel(self, level, obj=None):
 # ----------------------------------------------------------------------------------------------------------------------
        try:
            if obj is None:
                obj = self.bestGraph

            return (len(obj[level]))
        except Exception:
            raise

    ## Best graph printer.
    #  @param self  The object pointer.       
    def print(self):
# ----------------------------------------------------------------------------------------------------------------------
        for level in range(len(self.bestGraph)):
            print("----------------- Level %s -----------------" % level)
            print("Number of objects: %d" % len(self.bestGraph[level]))
            for i in range(self.itemsInLevel(level, self.bestGraph)):
                obj = self.bestGraph[level][i]
                print("Object: %s" % obj)
                print("Predecessor: %s" % obj.predecessor)
                print("Successor: %s" % obj.successor)
                print("Program ID: %s" % obj.program.id)
                print("Status: %s" % obj.status)
                print("Input: %s" % str(obj.inputs))
                print("Output: %s" % obj.output)
                print("Log prefix: %s" % obj.logPrefix)
                print("===================================================")

# ============================================== Abstract methods ======================================================

    ## Creates a task graph. This method is meant to be overridden (it is an abstract method).
    #  @param   self               The object pointer.
    #  @throw  NotImplementedError Thrown when the specific method is not implemented.
    @abstractmethod
    def _create(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")
        pass

    ## Generates machine-specific job scripts.
    #  @param  self                The object pointer.
    #  @throw  NotImplementedError Thrown when the specific method is not implemented.
    @abstractmethod
    def generateJobScripts(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")


    ##  Saves the workflow structure to the database using Job and Files models.
    #   This is an abstract method.
    #   @param  self                The object pointer.
    #   @throw  NotImplementedError Thrown when the specific method is not implemented.
    @abstractmethod
    def saveToDatabase(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")
        pass

# ============================================== Private methods =======================================================

    ## Chooses executables and their run configurations for each job in the task graph. 
    #  @param       self                The object pointer.
    #  @param [in]  allocation          (*BaseModel*) - Allocation object.
    #  @param [in]  hpc                 (*BaseModel*) - HPC object.
    #  @param [in]  mediumParameters    (*MediumParameters*) - Instance of MediumParameters class.
    def _chooseExecConfigurationAndEvaluate(self, allocation, hpc, mediumParameters):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # Update graph with the execution configuration for the allocation and hpc
            for i in range(len(self._graph)): # For each level
                level = self.getLevel(i, self._graph)
                for job in level: # For each job in the level
                    job.selectExecConfiguration(allocation, hpc, mediumParameters)
                    # Substitute by calling the PAgent class method
        except Exception as e:
            # Set maximum values so that this graph cannot pass the fitness function
            self._score = [inf, inf, inf]
            print(str(e))
        else:
            # Evaluate
            hours = self._countReservedCoreHours()
            self._score[0] = self._countWallClockTime()
            # TODO queueing time
            # self._score[1] Not implemented
            self._score[2] = hours * allocation.costPerHour
            # The queuing time is omitted so the computation time == comp. time + queuing time
            tmpQueuingTime = 0.0
            self._score[1] = self._score[0] + tmpQueuingTime
     
    ## Create a new dependency between two jobs and store it into the database.
    #  @param       self        The object pointer.
    #  @param [in]  job         (*BaseModel - Job class*) - Dependent job.
    #  @param [in]  predecessor (*BaseModel - Job class*) - Preceding job or a list of preceding jobs.
    #  @throw Exception If the record could not be created.
    def _createDependency(self, job, predecessor):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            if job is not None and predecessor is not None:
                if not isinstance(predecessor, list):
                    jd = db.JobDependency.create(job = job.id, predecessor = predecessor.databaseID)
                    jd.save()
                else:
                    for pred in predecessor:
                        jd = db.JobDependency.create(job = job.id, predecessor = pred.databaseID)
                        jd.save()
        except Exception:
            raise  
 
    ## Destroys objects in the temporary task graph and sets corresponding variables to None.
    #  @param self The object pointer.    
    def _cleanTemporaryGraph(self):
# ----------------------------------------------------------------------------------------------------------------------
        for level in range(len(self._graph)):
            del self._graph[level]
            
        self._graph  = None
        self._score  = None


    ## Creates a new File record in the database.
    #  @param       self     The object pointer.
    #  @param [in]  jobId    (*int*) - Job record's ID.
    #  @param [in]  files    (*string* | *list of strings*) - Contains file names. 
    #  @param [in]  fileType (*FileTypes enum class instance*) - Type of the file. 
    def _createFileRecord(self, jobId, files, fileType):
# ----------------------------------------------------------------------------------------------------------------------    
        fileType = db.FileType.get(db.FileType.label == fileType.name)
        if not (files is None) and files != "":
            # Only input and output files can be a list
            if isinstance(files, list):
                # the list may be nested -> create a flat list
                for i in self._flattenNestedList(files):
                    # Get or create a file record
                    try:
                        fileRec = db.File.get(db.File.job == jobId, db.File.name == i, db.File.type == fileType)
                    except db.File.DoesNotExist:
                        fileRec = db.File.create(job   = jobId,
                                                 name  = i,
                                                 type  = fileType)
                        fileRec.save()
            else:
                # Get or create a file record
                try:
                    fileRec = db.File.get(db.File.job == jobId, db.File.name == files, db.File.type == fileType)
                except db.File.DoesNotExist:
                    fileRec = db.File.create(job   = jobId,
                                             name  = files,
                                             type  = fileType)
                    fileRec.save()                     
                
   
    ## Add an element to the graph on the level. Works with the temporary graph, not the best one.
    #  @param       self    The object pointer.
    #  @param [in]  element (*BaseModel - Job class*) - Element to be added to the graph. 
    #  @param [in]  level   (*int*) - Level of the graph where the element is added to.
    def _addToGraph(self, element, level):
# ----------------------------------------------------------------------------------------------------------------------
        # check the key in the dictionary
        if level in self._graph:
            if isinstance(element, list): 
                self._graph[level].extend(element)
            else:    
                self._graph[level].append(element)
        else:
            self._graph[level] = [element]


    ## Sums reserved core hours from all jobs in the temporary graph.
    #  @param   self  The object pointer.
    #  @rtype   float
    #  @return  Reserved core hours for the whole task graph.
    #  @throw   Exception 
    def _countReservedCoreHours(self):
# ----------------------------------------------------------------------------------------------------------------------
        hours = 0.0
        try:
            for level in range(len(self._graph)):
                jobs = self.getLevel(level, self._graph)
                for job in jobs:
                    hours += job.reservedCoreHours
        except Exception:
            raise
        finally:
            return(hours)    
    
    ## Sums wallclock time from all jobs in the temporary graph.
    #  @param   self  The object pointer.
    #  @rtype   float
    #  @return  Maximum wallclock time for the whole task graph.    
    #  @throw   Exception         
    def _countWallClockTime(self):
# ----------------------------------------------------------------------------------------------------------------------
        time = 0.0
        try:     
            for level in range(len(self._graph)):
                jobs = self.getLevel(level, self._graph)
                for job in jobs:
                    time += job.execDetails[ExecDetails.WALLTIME.name]
        except Exception:
            raise
        finally:
            return(time)    

    ## Compares a contemporary dependency graph with the best one and updates the best one.
    #  If the contemporary graph is better, the best graph is updated. 
    #  @param       self        The object pointer.
    #  @param [in]  allocation  (*BaseModel*) - Pointer to the database *Allocation model*.
    #  @param [in]  hpc         (*BaseModel*) - Pointer to the database *HPC model*.
    #  @param [in]  alpha       (*float*) - Selectable ratio prioritizing the minimal computational cost or
    #                           the execution time. Default value is 0.5
    #  Formula f = alpha * price + (1.0 - alpha) * time
    def _compareAndUpdate(self, allocation, hpc, alpha = 0.5):
# ----------------------------------------------------------------------------------------------------------------------
        time     = self._score[0]    # Computational time
        bestTime = self.bestScore[0]
        if self._score[1] > 0.0    and (not isinf(self._score[1])) and \
           self.bestScore[1] > 0.0 and (not isinf(self.bestScore[1])): # Can we use computational time + queueing time?
            time     = self._score[1]
            bestTime = self.bestScore[1]

        # Formula = alpha * price + (1.0 - alpha) * time
        score     = alpha * self._score[2]      + (1.0 - alpha) * time
        bestScore = alpha * self.bestScore[2]   + (1.0 - alpha) * bestTime

        if score < bestScore:
            # Update the best graph
            self.bestGraph       = copy.deepcopy(self._graph) # Deep copy of a mutable object 
            self.bestScore       = copy.deepcopy(self._score)
            self._bestHpcAllocation = (hpc, allocation)


    ## Returns the actual time stamp in a form "Y-m-d_H-M-S".
    #  This is used for folders and files naming.
    #  @param self The object pointer.
    def _getActTimestampString(self):
# ----------------------------------------------------------------------------------------------------------------------
        return '{:%Y-%m-%d_%H-%M-%S}'.format(datetime.now())

    ## Converts a nested list to a flat list.
    #  @param       self        The object pointer.
    #  @param  [in] nestedList  Nested list.
    #  @rtype  list
    #  @return Flat list.
    def _flattenNestedList(self, nestedList):
# ----------------------------------------------------------------------------------------------------------------------
        flatList = []
        # Iterate over all the elements in given list
        for elem in nestedList:
            # Check if type of element is list
            if isinstance(elem, list):
                # Extend the flat list by adding contents of this element (list)
                flatList.extend(self._flattenNestedList(elem))
            else:
                # Append the elements to the list
                flatList.append(elem)
        return(flatList)


    ## Template loader for job scripts.
    #  @param       self The object pointer.
    #  @param [in]  template      (*string*) - Template from template structures.
    #  @param [in]  templateData  (*dictionary*) - Data.
    #  @throw Exception
    #  @see   template_structures in the DependencyGraph subclasses
    def _renderTemplate(self, template, templateHeader, templateData):
        # ----------------------------------------------------------------------------------------------------------------------
        # Test if templateData is empty
        if templateData:
            try:
                loadTemp   = jinjis(templateHeader + self.templates[template], undefined=StrictUndefined)
                renderTemp = loadTemp.render(**templateData)
                return (renderTemp)
            except Exception:
                raise
        else:
            return (self.templates[template])
# --------------------------------------- End of the Dependency Graph Class --------------------------------------------       
