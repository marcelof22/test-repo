#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         dependencygraph/_mock_workflow.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        A mock workflow used for testing and debugging.
#
# @version      1.3
#
# @date         10 December 2020 (created) \n
#               22 January  2024 (created)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.models.hpc import Hpc
from dependencygraph import DependencyGraph
from job import *
import logging
import fabric
import fabric.exceptions
import shutil


## MockWorkflow class.
#  This is a subclass of the DependencyGraph class.
#  The _create method is overridden here.
#  @param [in]  DependencyGraph     Parent class.
class MockWorkflow(DependencyGraph):
    ## @var logger
    #  Class attribute.
    logger = logging.getLogger(__name__)

    ## @var templates
    #  Submission script templates, stored as a dictionary, used within this workflow.
    templates = {}

    ## Creates a mock task graph for the workflow.
    #  @param       self                    The object pointer.
    #  @param [in]  args                    (*Optional*) Arguments passed to the function
    #                                       (depends on the simulation chain).
    def _create(self, args=None):
        # ----------------------------------------------------------------------------------------------------------------------
        try:
            # File names definition - we work only locally
            resultsFolder                 = self._tPRecord.baseFolderPath
            self._tPRecord.resultFileName = 'results.zip'

            # Zip the input file
            #with hide('running', 'stdout', 'stderr'):
            #result = fabric.api.local('zip -rj %s %s' % (os.path.join(resultsFolder,
            #                                                      self._tPRecord.resultFileName),
            #                                         resultsFolder))
            result = shutil.make_archive(resultsFolder, 'zip', os.path.join(resultsFolder, self._tPRecord.resultFileName))
            if result is None:
                self._tPRecord.errorNote = 'Output file could not be zipped.'
                raise fabric.exceptions.GroupException
        except Exception as e:
            raise

    ## Mock methods. Implements nothing.
    #  @param           self                The object pointer.
    #  @param   [in]    mediumParameters    (*MediumParameters object*) - Reference to the MediumParameters class.
    #  @param   [in]    remoteMachine       (*RemoteMachine object*)    - Reference to the RemoteMachine class.
    def generateJobScripts(self, mediumParameters, remoteMachine):
# ----------------------------------------------------------------------------------------------------------------------
        pass

    ## Mock methods. Implements nothing.
    #  @param       self            The object pointer.
    #  @param [in]  mediumParams    (*MediumParameters object*) - MediumParameters object.
    #  @param [in]  remoteMachine   (*RemoteMachine object*)    - Reference to the RemoteMachine class.
    def saveToDatabase(self, mediumParams, remoteMachine):
# ----------------------------------------------------------------------------------------------------------------------
        pass

    ## Overridden mock call method.
    #  @param           self                    The object pointer.
    #  @param [in]      simulationChainName     (*string*) - A *string* defining the simulation type.
    #  @param [in]      allocations             (*list*) - *List of Allocation objects* that may be used for the
    #                                           dependency graph remote computation.
    #  @param [in, out] tPRecord                (*BaseModel*) - Treatment Plan record.
    #  @param [in]      mediumParameters        (*mediumparameters*) - MediumParameters object.
    #  @param [in]      args                    (*Optional*) - Arguments passed to the function (depends on the
    #                                           simulation chain).
    def __call__(self, simulationChainName=None, allocations=None, tPRecord=None, mediumParameters=None, args=None):
# ----------------------------------------------------------------------------------------------------------------------
        self._tPRecord = tPRecord
        self._create()
        self._tPRecord.setStatus(TPStatus.FINALIZED)
        self._tPRecord.hpc = Hpc.get(Hpc.name == 'mock')
