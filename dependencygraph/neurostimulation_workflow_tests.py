# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         neurostimulation_workflow_tests.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Unit Tests for the Neurostimulation Workflow Class.
#
# @version      1.3
#
# @date         28 October  2020 (created) \n
#               19 November 2021 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

import  unittest
import  unittest.mock as mock
from    peewee import DoesNotExist
import  os
import  shutil
import  difflib

from    dependencygraph import DependencyGraph
from    dependencygraph._neurostim_workflow          import NeurostimWorkflow
from    app.routes.unittests.server_unittests_common import *
from    database.models import TreatmentPlan
from    remotemachine   import RemoteMachine

## The DependencyGraphClassTestCase.
#
#  This class serves for the Dependency Graph class unit testing.
#  DATA_UNITTESTS data are used in tests.
#  @param [in] unittest.TestCase
class NeurostimulationWorkflowClassTestCase(unittest.TestCase):

    ## Set up function.
    #  Executed before each test. Installs the database and created a database connection.
    #  @param self The object pointer.
    def setUp(self):
        install(DataSet.DATA_UNITTESTS)
        psqlDB.connection()

    ## Tear down function.
    #  Executed after each test. Closes the database connection.
    #  @param self The object pointer.
    def tearDown(self):
        psqlDB.close()

    ## Unit test of the DependencyGraph's factory method.
    #  @param self The object pointer.
    def test_factory(self):
        # Define a className - used to generate the class
        className = 'neurostim'
        result    = DependencyGraph.factory(className)

        self.assertIs(type(result), NeurostimWorkflow)

    ## Unit test of the DependencyGraph's factory method.
    #  @param self The object pointer.
    def test_factoryFailed(self):
        # Define a className - used to generate the class
        className = 'doesnotexist'

        with self.assertRaises(ValueError):
            result = DependencyGraph.factory(className)
            self.assertIsNone(result)

    ## Unit test for the private _create method.
    #  @param           self        The object pointer.
    #  @param   [in]    jobMock     (*MagicMock*) - Mocked Job object.
    @mock.patch('dependencygraph._neurostim_workflow.Job')
    def test_create(self, jobMock):
        # Define a className - used to generate the class
        className       = 'neurostim'
        graph           = DependencyGraph.factory(className)
        graph._tPRecord = mock.MagicMock()

        sonications          = 1
        mediumParametersMock = mock.MagicMock(timeStepsAb = 1, timeStepsFw = 1, timeStepsTh = 1)
        graph._create(mediumParametersMock, sonications)
        # check the graph has 7 levels, one task in each level
        self.assertTrue(len(graph._graph) == 7)
        items = sum([len(graph._graph[level]) for level in graph._graph if isinstance(graph._graph[level], list)])
        self.assertTrue(items == 7)

        sonications = 10
        graph._create(mediumParametersMock, sonications)
        # check the graph has 7 levels
        self.assertTrue(len(graph._graph) == 7)
        # check there are 25 tasks in all levels (1 + 10 + 1 + 1 + 10 + 1 + 1 + 1)
        items = sum([len(graph._graph[level]) for level in graph._graph if isinstance(graph._graph[level], list)])
        self.assertTrue(items == 25)

    ## Unit test for the saveToDatabase method.
    #  @param           self        The object pointer.
    #  @param   [in]    jobMock     (*MagicMock*) - Mocked Job object.
    @mock.patch('dependencygraph._neurostim_workflow.db.Job')
    def test_saveToDatabase(self, jobMock):
        # Define a className - used to generate the class
        className       = 'neurostim'
        graph           = DependencyGraph.factory(className)
        # Define mock objects
        graph._createDependency                        = mock.MagicMock()
        graph._createFileRecord                        = mock.MagicMock()
        graph._tPRecord                                = mock.MagicMock()
        graph.logger                                   = mock.MagicMock()
        taskMock                                       = mock.MagicMock()
        graph._bestGraph                               = {0: [taskMock], 1: [taskMock, taskMock], 2: [taskMock]}
        mediumParamsMock                               = mock.MagicMock()
        remoteMachineMock                              = mock.MagicMock()
        jobMock.get.return_value                       = mock.MagicMock()
        jobMock.get.return_value.save                  = mock.MagicMock(return_value = mock.NonCallableMagicMock())
        jobMock.create.return_value                    = mock.MagicMock()

        # (1) success, update existing database records
        graph.saveToDatabase(mediumParamsMock, remoteMachineMock)

        self.assertTrue(jobMock.get.called)
        jobMock.create.assert_not_called()
        self.assertTrue(jobMock.get.return_value.save.called)
        self.assertTrue(graph._createDependency.called)
        self.assertTrue(graph._createFileRecord.called)
        self.assertTrue(graph._tPRecord.setStatus.called)

        # (2) success, create new database records
        jobMock.reset_mock()
        graph._createDependency.reset_mock()
        graph._createFileRecord.reset_mock()
        jobMock.get.side_effect = DoesNotExist

        graph.saveToDatabase(mediumParamsMock, remoteMachineMock)

        self.assertTrue(jobMock.get.called)
        self.assertTrue(jobMock.create.called)
        self.assertTrue(jobMock.create.return_value.save.called)
        self.assertTrue(graph._createDependency.called)
        self.assertTrue(graph._createFileRecord.called)
        self.assertTrue(graph._tPRecord.setStatus.called)

        # (3) failure
        jobMock.reset_mock()
        graph._createDependency.reset_mock()
        graph._createFileRecord.reset_mock()
        jobMock.get.side_effect = ValueError

        self.assertRaises(ValueError, graph.saveToDatabase, mediumParamsMock, remoteMachineMock)
        self.assertTrue(jobMock.get.called)
        self.assertFalse(jobMock.create.called)
        self.assertFalse(jobMock.create.return_value.save.called)
        self.assertFalse(graph._createDependency.called)
        self.assertFalse(graph._createFileRecord.called)
        self.assertTrue(graph.logger.exception.called)


    ## Unit test for the generateJobScripts method.
    #  @param           self            The object pointer.
    #  @param   [in]    fabricMock      (*MagicMock*) - Mocked fabric.api object.
    #  @param   [in]    timeStampMock   (*MagicMock*) - Mocked function generating a time stamp string.
    @mock.patch('dependencygraph.NeurostimWorkflow._getActTimestampString', return_value = 'YYYY-MM-DD_HH-MM-SS')
    @mock.patch('dependencygraph._neurostim_workflow.fabric')
    @mock.patch('remotemachine._barbora.fabric.Connection',    return_value = mock.MagicMock())
    @mock.patch('remotemachine._barbora.Path', return_value=mock.MagicMock())
    @mock.patch('remotemachine.RemoteMachine.tryConnection')
    def test_generateJobScripts(self, tryMock, pathMock, connectionMock, fabricMock, timeStampMock):
        tpId   = 1
        testTP = TreatmentPlan.get(TreatmentPlan.id == tpId)

        # Create a temporary folder for job scripts
        tmpTemplate = os.path.join(os.getcwd(), 'tmp_%d')
        tmpFolder   = tmpTemplate % tpId

        # barbora - pbs based machine
        remoteMachine = RemoteMachine.factory('barbora', 'mockuser', testTP)
        remoteMachine._tempPathTemplate = tmpTemplate
        remoteMachine.uploadFile        = mock.MagicMock()
        remoteMachine.submitJob         = mock.MagicMock()
        remoteMachine._adminName        = 'adminname'


        # Define a className - used to generate the class
        className        = 'neurostim'
        graph            = DependencyGraph.factory(className)
        graph.bestScore  = [1, 1, 1]
        graph._bestHpcAllocation = [testTP.id, testTP.allocation]
        mediumParamsMock = mock.MagicMock(workflowName = className,
                                          timeStepsAb  = [1],
                                          timeStepsFw  = [1],
                                          timeStepsTh  = [1])

        # Create graph
        sonications = 1
        graph(className, [testTP.allocation], testTP, mediumParamsMock, (sonications))
        # generate job scripts
        graph.generateJobScripts(mediumParamsMock, remoteMachine)

        # Compare created job scripts with the reference ones
        referenceFolderPath = os.path.join(os.getcwd(),
                                           'dependencygraph/unittests/neurostimulation_test_data/matlab_files')
        referenceFiles      = [file for file in os.listdir(referenceFolderPath) if file.endswith('.pbs')]
        referenceFiles      = sorted(referenceFiles, key = lambda file: file[-7:-4]) # sort files using task id

        testFiles           = [file for file in os.listdir(tmpFolder) if file.endswith('.pbs')]
        testFiles           = sorted(testFiles, key = lambda file: file[-7:-4]) # sort files using task id

        bFailed = False # Has the test failed?
        for fileNo in range(len(referenceFiles)): # Go file by file
            # Compare files line by line
            with open(os.path.join(referenceFolderPath, referenceFiles[fileNo]), 'r') as refFile:
                with open(os.path.join(tmpFolder, testFiles[fileNo]), 'r') as testFile:
                    diff = difflib.unified_diff(refFile.readlines(),
                                                testFile.readlines(),
                                                fromfile = referenceFiles[fileNo],
                                                tofile   = testFiles[fileNo],
                                                )
                    for line in diff:
                        bFailed = True # Test failed, two files differ
                        print(line)
        if bFailed:
            self.fail("Job scripts differ! Check the files and delete the test folder manually: %s " % tmpFolder)
        else:
            # Delete the temporary folder
            try:
                shutil.rmtree(tmpFolder)
            except OSError as e:
                print("Error: %s : %s" % (tmpFolder, e.strerror))
