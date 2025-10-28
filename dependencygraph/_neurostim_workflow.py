#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         dependencygraph/_neurostim_workflow.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Template for the neurostimulation workflow.
#
# @version      1.3
#
# @date         17 August  2020 (created) \n
#               21 January 2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from dependencygraph      import DependencyGraph
from performancecollector import PerformanceCollector
from common               import *  # Enumerations
from job                  import *
import peewee
import logging
import fabric

## NeurostimWorkflow class.
#  This is a subclass of the DependencyGraph class.
#  The _create method is overridden here.
#  @param [in]  DependencyGraph     Parent class.
class NeurostimWorkflow(DependencyGraph):

    ## @var logger
    #  Class attribute.
    logger = logging.getLogger(__name__)

    ## @var templates
    #  Submission script templates, stored as a dictionary, used within this workflow.
    #  Keys: matlab_pbs, general_pbs, retrieve_args_pbs
    templates = {
        'matlab_pbs': """

export OMP_PROC_BIND=true
export OMP_PLACES=cores

#load modules
{{ module_load_cmd }}

matlab -nosplash -nodesktop -nojvm -nodisplay -r \
"addpath('/home/{{ admin_name }}/dispatcher/programs/k-wave-matlab-neurostim/k-Wave'); \
addpath('/home/{{ admin_name }}/dispatcher/programs/k-wave-matlab-neurostim/k-plan-qms-sem/toolbox'); \
addpath('/home/{{ admin_name }}/dispatcher/programs/k-wave-matlab-neurostim/k-plan-qms-sem/scripts'); \
addpath('/home/{{ admin_name }}/dispatcher/programs/k-wave-matlab-neurostim/off-grid-sources'); \
addpath('/home/{{ admin_name }}/dispatcher/programs/k-wave-matlab-neurostim/k-plan-qms-sem/viewers'); \
addpath('{{ path_to_binary }}'); \
{{ program_cmd_line }}; \
quit;" > {{ log_file }} 2> {{ err_file }}
exit """,

        'general_pbs': """

export OMP_PROC_BIND=true
export OMP_PLACES=cores

#load modules
{{ module_load_cmd }}

# Set paths
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/runtime/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/bin/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/sys/os/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/sys/opengl/lib/glnxa64

{{ program_cmd_line }}""",

        'retrieve_args_pbs': """

export OMP_PROC_BIND=true
export OMP_PLACES=cores

#load modules
{{ module_load_cmd }}

# Set paths
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/runtime/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/bin/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/sys/os/glnxa64:\
/home/{{ admin_name }}/dispatcher/programs/MatlabRuntime/2021a/sys/opengl/lib/glnxa64

flags=$(h5dump -a /output_flags {{ kwave_file }} | grep -o '" --p_raw.*"' | sed 's/"//g')

{{ program_cmd_line }}"""
        }

    ## Workflow generator.
    #  This is a specialized function.
    #  Workflow structure:
    #  Aberration Correction Pre-processor -> [k-Wave Simulation]* -> Aberration Correction Post-processor ->
    #  Forward Planning Pre-processor -> [k-Wave Simulation]* -> Forward Planning Post-processor -> Thermal Simulation
    #  @param       self               The object pointer.
    #  @param [in]  mediumParameters  (*mediumparameters*) - MediumParameters object.
    #  @param [in]  sonications       (*int*) - The number of sonications.
    #  @throw Exception Error in creating a graph.
    def _create(self, mediumParameters, sonications):
# ----------------------------------------------------------------------------------------------------------------------
        # Definition of file names
        aberCorrPreOutput        = "aber_corr_pre_output_%d.h5"    # k-Wave simulation inputs /
                                                                   # Aberration correction pre-proc. output
        aberCorrPostInput        = "aber_corr_post_input_%d.h5"    # k-Wave simulation outputs /
                                                                   # Aberration correction post-proc. inputs
        forwardPlanningPreOutput = "fw_planning_pre_output_%d.h5"  # Forward planning pre-processor output /
                                                                   # k-Wave simulation input
        forwardPlanningPostInput = "fw_planning_post_input_%d.h5"  # Forward planning post-processor inputs /
                                                                   # k-Wave simulation outputs
        heatDepositionFile       = "heat_deposition_file_%d.h5"    # Optional forward planning post-processor output /
                                                                   # Thermal simulation optional input
        outputPlanningFile       = "output_planning_file.h5"       # Thermal simulation output

        try:
            # specific task-type configuration for this chain
            configuration = []
            if (isinstance(mediumParameters.timeStepsAb, int)  and mediumParameters.timeStepsAb > 0) or \
               (isinstance(mediumParameters.timeStepsAb, list) and sum(mediumParameters.timeStepsAb) > 0):
                configuration.append(ProgType.ABERRATION_CORRECTION_PREPROCESSOR)
                configuration.append(ProgType.ABERRATION_CORRECTION_SIMULATION)
                configuration.append(ProgType.ABERRATION_CORRECTION_POSTPROCESSOR)
            if (isinstance(mediumParameters.timeStepsFw, int)  and mediumParameters.timeStepsFw > 0) or \
               (isinstance(mediumParameters.timeStepsFw, list) and sum(mediumParameters.timeStepsFw) > 0):
                configuration.append(ProgType.FORWARD_PLANNING_PREPROCESSOR)
                configuration.append(ProgType.FORWARD_PLANNING_SIMULATION)
                configuration.append(ProgType.FORWARD_PLANNING_POSTPROCESSOR)
            if (isinstance(mediumParameters.timeStepsTh, int)  and mediumParameters.timeStepsTh > 0) or \
               (isinstance(mediumParameters.timeStepsTh, list) and sum(mediumParameters.timeStepsTh) > 0):
                configuration.append(ProgType.THERMAL_SIM)

            # Number of dependency levels
            simSteps = len(configuration)
            # Create an empty graph
            for step in range(simSteps):
                self._graph[step] = []

            # Fill sonication numbers into file names
            aberCorrPreOutputs        = [aberCorrPreOutput % i        for i in range(sonications)]
            aberCorrPostInputs        = [aberCorrPostInput % i        for i in range(sonications)]
            forwardPlanningPreOutputs = [forwardPlanningPreOutput % i for i in range(sonications)]
            forwardPlanningPostInputs = [forwardPlanningPostInput % i for i in range(sonications)]
            heatDepositionFiles       = [heatDepositionFile % i       for i in range(sonications)]

            # Definition of inputs and outputs for each graph level
            insOuts    = {}
            # hard-coded file names - (inputs), (outputs)
            insOuts[ProgType.ABERRATION_CORRECTION_PREPROCESSOR]  = [(self._tPRecord.planFileName, aberCorrPreOutputs),
                                                                     (None)]
            insOuts[ProgType.ABERRATION_CORRECTION_SIMULATION]    = [(aberCorrPreOutputs), (aberCorrPostInputs)]
            insOuts[ProgType.ABERRATION_CORRECTION_POSTPROCESSOR] = [(self._tPRecord.planFileName, aberCorrPostInputs),
                                                                     (outputPlanningFile)]
            inputFile = self._tPRecord.planFileName # For forward planning preprocessor and postprocessor
            if (type(mediumParameters.timeStepsAb) is int and mediumParameters.timeStepsAb > 0) or \
               (type(mediumParameters.timeStepsAb) is list and sum(mediumParameters.timeStepsAb) > 0):
                inputFile = outputPlanningFile

            insOuts[ProgType.FORWARD_PLANNING_PREPROCESSOR]       = [(inputFile, forwardPlanningPreOutputs),
                                                                     (None)]
            insOuts[ProgType.FORWARD_PLANNING_SIMULATION]         = [(forwardPlanningPreOutputs),
                                                                     (forwardPlanningPostInputs)]
            insOuts[ProgType.FORWARD_PLANNING_POSTPROCESSOR]      = [(inputFile, forwardPlanningPostInputs),
                                                                     (outputPlanningFile, heatDepositionFiles)]
            inputFile = self._tPRecord.planFileName # In a case that both AB and FW phases were skipped
            if ((type(mediumParameters.timeStepsAb) is int and mediumParameters.timeStepsAb > 0) or \
                (type(mediumParameters.timeStepsAb) is list and sum(mediumParameters.timeStepsAb) > 0)) or \
               ((type(mediumParameters.timeStepsFw) is int and mediumParameters.timeStepsFw > 0) or \
                (type(mediumParameters.timeStepsFw) is list and sum(mediumParameters.timeStepsFw) > 0)):
                inputFile = outputPlanningFile

            insOuts[ProgType.THERMAL_SIM]                         = [(inputFile, heatDepositionFiles),
                                                                     (outputPlanningFile)]

            predecessor = None
            for level, progType in enumerate(configuration):
                if progType == ProgType.ABERRATION_CORRECTION_SIMULATION or \
                     progType == progType.FORWARD_PLANNING_SIMULATION:
                    predecessors = []
                    for s in range(sonications):
                        # Create a new Job object - task type, predecessor, output(s), input(s)
                        outputs = insOuts[progType][1][s]
                        inputs  = insOuts[progType][0][s]
                        task    = Job(configuration[level],
                                   predecessor,
                                   list(outputs) if isinstance(outputs, list) or isinstance(outputs, tuple) else outputs,
                                   list(inputs) if isinstance(inputs, list) or isinstance(inputs, tuple) else inputs)
                        self._addToGraph(task, level)
                        # update successor(s) in the previous tasks
                        try:  # if level is 0 or there is no predecessor, Exception is thrown - we do not want to exit
                            for t in self.getLevel(level - 1, self._graph):
                                t.successor = task
                        except Exception:
                            pass
                        # set predecessor for the next iteration
                        predecessors.append(task)
                    predecessor = predecessors
                else:  # gathering/pipeline
                    # task type, predecessor, output(s), input(s)
                    outputs = insOuts[progType][1]
                    inputs  = insOuts[progType][0]
                    task    = Job(configuration[level],
                                  predecessor,
                                  list(outputs) if isinstance(outputs, list) or isinstance(outputs, tuple) else outputs,
                                  list(inputs) if isinstance(inputs, list) or isinstance(inputs, tuple) else inputs)
                    self._addToGraph(task, level)
                    # update successor(s) in the previous tasks
                    try:  # if level is 0 or there is no predecessor, Exception is thrown - we do not want to exit
                        for t in self.getLevel(level - 1, self._graph):
                            t.successor = task
                    except Exception:
                        pass
                    # set predecessor for the next iteration
                    predecessor = task
        except Exception as e:
            self.logger.exception("[TP ID: %d]: Error in NeurostimWorkflow._create: %s" % (self._tPRecord.getId, e),
                                  exc_info=True)
            raise


    ## Generates machine-specific job scripts.
    #  @param           self                The object pointer.
    #  @param   [in]    mediumParameters    Reference to the MediumParameters class.
    #  @param   [in]    remoteMachine       (*RemoteMachine object*) - Reference to the RemoteMachine class.
    #  @throw Exception If something bad happened when communication with a remote machine.
    def generateJobScripts(self, mediumParameters, remoteMachine):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # For each job in the graph
            # Uses information from the planning file and the configuration file
            tStamp       = self._getActTimestampString()
            prefixString = "jscript_"
            namePrefix   = prefixString + str(mediumParameters.workflowName)

            # Add TP ID into the paths
            planPath     = remoteMachine.remoteScratchPath % (self._tPRecord.getAllocation.name.lower(),
                                                              self._tPRecord.getId)
            jScriptsPath = remoteMachine.jobScriptsPath    % self._tPRecord.getId
            resultsPath  = remoteMachine.resultsPath       % (self._tPRecord.getAllocation.name.lower(),
                                                              self._tPRecord.getId)

            # Define input and output commands for each level - [input commands], [output commands]
            paramDef = {}
            # Aberration Corr. Preprocessor
            paramDef[ProgType.ABERRATION_CORRECTION_PREPROCESSOR]  = [["--input_planning_file", "--kwave_files"], []]
            # Aberration Corr. Simulation
            paramDef[ProgType.ABERRATION_CORRECTION_SIMULATION]    = [["-i"], ["-o"]]
            # Aberration Corr. Postprocessor
            paramDef[ProgType.ABERRATION_CORRECTION_POSTPROCESSOR] = [["--input_planning_file", "--kwave_files"],
                                                                      ["--output_planning_file"]]
            # Forward Planning Preprocessor
            paramDef[ProgType.FORWARD_PLANNING_PREPROCESSOR]       = [["--input_planning_file", "--kwave_files"], []]
            # Forward Planning Simulation
            paramDef[ProgType.FORWARD_PLANNING_SIMULATION]         = [["-i"], ["-o"]]
            # Forward Planning Postprocessor
            paramDef[ProgType.FORWARD_PLANNING_POSTPROCESSOR]      = [["--input_planning_file", "--kwave_files"],
                                                                      ["--output_planning_file", "--heat_deposition_files"]]
            # Thermal Simulation
            paramDef[ProgType.THERMAL_SIM]                         = [["--input_planning_file", "--heat_deposition_files"],
                                                                      ["--output_planning_file"]]

            # Upload the planning file to the remote
            remoteMachine.uploadFile(os.path.join(self._tPRecord.baseFolderPath, self._tPRecord.planFileName), planPath)

            # for each level in the dependency graph
            for level in range(len(self.bestGraph)):
                actLvl = self.getLevel(level)
                # for each job in the actual level, i is an index of a job
                for job, i in zip(actLvl, range(self.itemsInLevel(level))):
                    # Create a new submission script for a job
                    scriptName      = namePrefix + "_" + str(tStamp) + "_" + str(level) + "_" + str(i) + ".pbs"
                    job.fileName    = scriptName
                    logFileName     = '%s_%s_%d_%d.log' % (job.logPrefix, tStamp, level, i)
                    errFileName     = '%s_%s_%d_%d.err' % (job.logPrefix, tStamp, level, i)
                    job.logFileName = logFileName
                    job.errFileName = errFileName

                    # Update input and output file paths
                    inputs = None
                    path   = planPath
                    if isinstance(job.inputs, list):
                        inputs = []
                        for file in job.inputs:
                            if isinstance(file, list): # there may be sublists -> file = [subfile1, subfile2, ...]
                                subfiles = []
                                for subfile in file:
                                    path = resultsPath if subfile == "output_planning_file.h5" else planPath
                                    subfiles.append(os.path.join(path, subfile))
                                inputs.append((subfiles))
                            else:
                                path = resultsPath if file == "output_planning_file.h5" else planPath
                                inputs.append(os.path.join(path, file))
                    else:
                        path = resultsPath if job.output == "output_planning_file.h5" else planPath
                        inputs = os.path.join(path, job.inputs)

                    outputs = None
                    path    = planPath
                    if isinstance(job.output, list):
                        outputs = []
                        for file in job.output:
                            if isinstance(file, list): # there may be sublists -> file = [subfile1, subfile2, ...]
                                subfiles = []
                                for subfile in file:
                                    path = resultsPath if subfile == "output_planning_file.h5" else planPath
                                    subfiles.append(os.path.join(path, subfile))
                                outputs.append((subfiles))
                            else:
                                path = resultsPath if file == "output_planning_file.h5" else planPath
                                outputs.append(os.path.join(path, file))
                    elif isinstance(job.output, str):
                        path = resultsPath if job.output == "output_planning_file.h5" else planPath
                        outputs = os.path.join(path, job.output)
                    else: # No output, None
                        pass


                    # Load modules
                    moduleCmdString = "%s " % remoteMachine.modulesLoadCmd
                    hpc             = self._tPRecord.hpc
                    # @TODO this is temporary
                    modules         = None
                    modules         = db.AllowedCode.get(db.AllowedCode.hpc == hpc,
                                                 db.AllowedCode.hpc_queue == db.HpcQueue.get
                                                 (db.HpcQueue.name == job.execDetails[ExecDetails.QUEUE.name],
                                                  db.HpcQueue.hpc == hpc),  # This is temporary
                                                  db.AllowedCode.implementation_details ==
                                                  job.program.implementation_details).modules
                    if modules is not None:
                        for module in modules.split(" "):
                            moduleCmdString += "%s " % module
                    else:
                        moduleCmdString = ""

                    cmdLineProgram = ''
                    inputFiles     = ''

                    # Remove extension
                    binaryPath   = os.path.splitext(job.program.binaryPath)[0]
                    pathToBinary = os.path.dirname(binaryPath)
                    # ------------------------------------------------------------------------------------------------ #
                    # ------------------------------------- The hard-coded part -------------------------------------- #
                    # ------------------------------------------------------------------------------------------------ #
                    # There two type of code in this workflow - Matlab and C/C++
                    if job.program.implementation_details.is_matlab:
                        # Only inputs are supported - change the order of files for post-processors and
                        # thermal simulation
                        if job.phaseName == ProgType.ABERRATION_CORRECTION_POSTPROCESSOR or \
                            job.phaseName == ProgType.THERMAL_SIM:
                            inputs = [inputs[0], outputs, inputs[1]]
                        if job.phaseName == ProgType.FORWARD_PLANNING_POSTPROCESSOR:
                            inputs = [inputs[0], outputs[0], inputs[1], outputs[1]]

                        # Templates for commands:
                        # 1. 'singlefile', {'file1' 'file2'}
                        # 2. 'singlefile', 'singlefile', {'file1' 'file2'}
                        # 3. 'singlefile', 'singlefile', {'file1' 'file2'}, {'file1' 'file2'}
                        # => binaryPath(any number above)
                        cmdLineProgram = "%s(" % os.path.basename(binaryPath)
                        # Get number of items in a list
                        items = len(inputs)
                        for inFile, cnt in zip(inputs, range(items)):
                            if cnt > 0 and cnt < items:
                                cmdLineProgram += ", "
                            if isinstance(inFile, str):
                                cmdLineProgram += "\'%s\'" % inFile
                            else: # it is a list
                                cmdLineProgram += "{" + " ".join(["\'%s\'" % s for s in inFile]) + "}"
                        cmdLineProgram += ")"
                    else:
                        ## Prepares the input for Program.cmdLineProgram.
                        #  @param   [in] paramList    (*list*) - List of program parameters.
                        #  @rtype   None | string | list
                        #  @return  Based of the list content, it return either None, string, or a list.
                        def _paramOrNone(paramList):
                            if len(paramList) == 0:
                                return(None)
                            elif len(paramList) == 1:
                                return(paramList[0]) # string
                            else:
                                return(paramList)

                        verboseParam = ""
                        if job.phaseName == ProgType.ABERRATION_CORRECTION_SIMULATION or \
                            job.phaseName == ProgType.FORWARD_PLANNING_SIMULATION:
                            verboseParam = '--verbose 2'
                        cmdLineProgram = job.program.cmdLineProgram(
                            inputCmd   = _paramOrNone(paramDef[job.phaseName][0]),
                            inputFile  = inputs,
                            iBrackets  = ('"', '"'),
                            outputCmd  = _paramOrNone(paramDef[job.phaseName][1]),
                            outputFile = outputs,
                            oBrackets  = ('"', '"'),
                            divider    = ';',
                            logFile    = os.path.join(resultsPath, logFileName),
                            errFile    = os.path.join(resultsPath, errFileName),
                            parameters = '${flags} %s' % verboseParam)

                    # If execution details are not specified, use the global settings
                    templateData = {str(ExecDetails.QUEUE): job.execDetails[ExecDetails.QUEUE.name] if \
                        job.execDetails[ExecDetails.QUEUE.name] is not None else remoteMachine.jobSubmissionDetails[str(ExecDetails.QUEUE)],
                                    str(ExecDetails.NODES): job.execDetails[ExecDetails.NODES.name] if \
                                        job.execDetails[ExecDetails.NODES.name] is not None else remoteMachine.jobSubmissionDetails[
                                        str(ExecDetails.NODES)],
                                    str(ExecDetails.GPUS): job.execDetails[ExecDetails.GPUS.name] if \
                                        job.execDetails[ExecDetails.GPUS.name] is not None else
                                    remoteMachine.jobSubmissionDetails[
                                        str(ExecDetails.GPUS)],
                                    str(ExecDetails.MPI): job.execDetails[ExecDetails.MPI.name] if \
                                        job.execDetails[ExecDetails.MPI.name] is not None else remoteMachine.jobSubmissionDetails[
                                        str(ExecDetails.MPI)],
                                    str(ExecDetails.OMP): job.execDetails[ExecDetails.OMP.name] if \
                                        job.execDetails[ExecDetails.OMP.name] is not None else remoteMachine.jobSubmissionDetails[
                                        str(ExecDetails.OMP)],
                                    str(ExecDetails.WALLTIME):
                                        walltimeToStr(job.execDetails[ExecDetails.WALLTIME.name]) if \
                                            job.execDetails[ExecDetails.WALLTIME.name] is not None else \
                                            remoteMachine.jobSubmissionDetails[str(ExecDetails.WALLTIME)],
                                    str(ExecDetails.OUTPUT): job.execDetails[ExecDetails.OUTPUT.name] if \
                                        job.execDetails[ExecDetails.OUTPUT.name] is not None else remoteMachine.jobSubmissionDetails[
                                        str(ExecDetails.OUTPUT)],
                                    'project':          self._tPRecord.allocation.name,
                                    'job_name':         '%s_%d_%d' % (job.logPrefix, level, i),
                                    'module_load_cmd':  moduleCmdString,
                                    'program_cmd_line': cmdLineProgram,
                                    'path_to_binary':   pathToBinary,
                                    'log_file':         os.path.join(resultsPath, logFileName),
                                    'err_file':         os.path.join(resultsPath, errFileName),
                                    'input_files':      inputFiles,
                                    'kwave_file':       inputs,
                                    'results_path':     resultsPath,
                                    'admin_name':       remoteMachine.adminName}

                    # Generate the submission script
                    script = self._renderTemplate(job.program.templateName, remoteMachine.jobScriptHeader, templateData)

                    # Create a job script file
                    os.makedirs(os.path.dirname('%s/%s' % (remoteMachine.localTempPath % self._tPRecord.getId,
                                                           scriptName)),
                                exist_ok=True)

                    # In case of error, IOError is thrown
                    with open('%s/%s' % (remoteMachine.localTempPath % self._tPRecord.getId, scriptName), 'w+') \
                            as pbsScript:
                        pbsScript.write(script)
                    # Upload the file to the remote
                    remoteMachine.uploadFile(os.path.join(remoteMachine.localTempPath % self._tPRecord.getId,
                                                          scriptName), jScriptsPath)

                    # Submit the job to the queue on the remote
                    # Raises fabric.exceptions.NetworkError
                    currentlySubmitted, submittable = remoteMachine.getSubmittedJobsLimits()
                    if currentlySubmitted < submittable:
                        with remoteMachine.connection.hide('running', 'stdout', 'stderr'):
                            try:
                                if isinstance(job.predecessor, list):
                                    predecessorId = [j.jobID for j in job.predecessor]
                                else:
                                    predecessorId = job.predecessor.jobID
                            except AttributeError:  # Job has no predecessor
                                predecessorId = None
                            jobId         = remoteMachine.submitJob(scriptName, predecessorId)
                            job.jobID     = jobId
                    else:
                        job.status = JobStatus.TO_SUBMIT
                # for job, i
            # for level
        except Exception as e:
            self.logger.exception("[TP ID = %d]: Error in NeurostimWorkflow.generateJobScripts: %s" %
                                  (self._tPRecord.getId, e), exc_info=True)
            raise  # reraise errors

    ## Create or update the database Job record. JobDependency, File, TreatmentPlan and KWaveScaling records are
    #  created or updated as well. Method works with the bestGraph.
    #  According to the dependency graph, Job records are created under the particular treatment plan record.
    #  @param           self            The object pointer.
    #  @param   [in]    mediumParams    (*MediumParameters object*) - MediumParameters object.
    #  @param   [in]    remoteMachine   (*RemoteMachine object*) - Reference to the RemoteMachine class.
    #  @throw Exception If the record could not be saved.
    def saveToDatabase(self, mediumParams, remoteMachine):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            tpId              = self._tPRecord.id
            tpHpc             = self._tPRecord.hpc
            queuedStatusId    = db.JobState.get(db.JobState.name == JobStatus.QUEUED.name).id
            toSubmitStatusId  = db.JobState.get(db.JobState.name == JobStatus.TO_SUBMIT.name).id
            partiallySubmited = False

            for level in range(len(self.bestGraph)):
                for job, i in zip(self.getLevel(level), range(self.itemsInLevel(level))):
                    if job.status == JobStatus.TO_SUBMIT:
                        partiallySubmited = True
                    # Get or create a job record
                    jobRec = None
                    try:
                        jobRec = db.Job.get(db.Job.pbs_id == job.jobID, db.Job.treatment_plan == tpId)
                    except peewee.DoesNotExist:
                        jobRec = db.Job.create(status              = toSubmitStatusId \
                                                                        if job.status == JobStatus.TO_SUBMIT \
                                                                            else queuedStatusId,
                                               treatment_plan      = tpId,
                                               pbs_id              = job.jobID,
                                               job_phase           = job.logPrefix,
                                               file_name           = job.fileName,
                                               run                 = job.program,
                                               nodes_number        = job.execDetails[ExecDetails.NODES.name],
                                               wall_clock          = job.execDetails[ExecDetails.WALLTIME.name],
                                               core_hours_reserved = job.reservedCoreHours)
                        jobRec.save()
                    else:  # Update the record
                        jobRec.status              = toSubmitStatusId if job.status == JobStatus.TO_SUBMIT \
                                                         else queuedStatusId,
                        jobRec.job_phase           = job.logPrefix
                        jobRec.file_name           = job.fileName
                        jobRec.run                 = job.program
                        jobRec.nodes_number        = job.execDetails[ExecDetails.NODES.name]
                        jobRec.wall_clock          = job.execDetails[ExecDetails.WALLTIME.name]
                        jobRec.core_hours_reserved = job.reservedCoreHours
                        jobRec.save()

                    job.databaseID = jobRec.id
                    # create job dependency - skip level 0 (database IDs are not known yet)
                    if level != 0:
                        self._createDependency(jobRec, job.predecessor)

                    # Create File records - input, output, err, log, sscript
                    self._createFileRecord(job.databaseID, job.inputs, FileTypes.INPUT)
                    self._createFileRecord(job.databaseID, job.output, FileTypes.OUTPUT)
                    self._createFileRecord(job.databaseID, job.logFileName, FileTypes.LOG)
                    self._createFileRecord(job.databaseID, job.fileName, FileTypes.SSCRIPT)
                    # @TODO: err files
                    # Create a record in the KWaveScaling table
                    timeSteps = 0.0
                    if job.logPrefix == ProgType.ABERRATION_CORRECTION_SIMULATION.name:
                        if isinstance(mediumParams.timeStepsAb, list):
                            timeSteps = mediumParams.timeStepsAb[i]
                        else:
                            timeSteps = mediumParams.timeStepsAb
                    elif job.logPrefix == ProgType.FORWARD_PLANNING_SIMULATION.name:
                        if isinstance(mediumParams.timeStepsFw, list):
                            timeSteps = mediumParams.timeStepsFw[i]
                        else:
                            timeSteps = mediumParams.timeStepsFw
                    elif job.logPrefix == ProgType.THERMAL_SIM.name:
                        if isinstance(mediumParams.timeStepsTh, list):
                            timeSteps = mediumParams.timeStepsTh[i]
                        else:
                            timeSteps = mediumParams.timeStepsTh

                    if job.logPrefix == ProgType.ABERRATION_CORRECTION_SIMULATION.name or \
                       job.logPrefix == ProgType.FORWARD_PLANNING_SIMULATION.name or \
                       job.logPrefix == ProgType.THERMAL_SIM.name:
                        collector = PerformanceCollector.factory(mediumParams.inputType.value)
                        collector.createRecord(x              = mediumParams.dimensions[0],
                                               y              = mediumParams.dimensions[1],
                                               z              = mediumParams.dimensions[2],
                                               resourceFK     = tpHpc,
                                               binaryFK       = job.program,
                                               jobFK          = jobRec,
                                               timesteps      = timeSteps,
                                               codeTypeFK     = db.CodeType.get(db.CodeType.name == job.logPrefix),
                                               nodes          = job.execDetails[ExecDetails.NODES.name],
                                               isAbs          = mediumParams.isAbsorptive,
                                               isLinear       = mediumParams.isLinear,
                                               isHomogeneous  = mediumParams.isHomogeneous,
                                               isAxisymmetric = mediumParams.isAxisymmetric,
                                               isElastic      = mediumParams.isElastic)
        except Exception as e:
            self.logger.exception("[TP ID = %d]: Error in NeurostimWorkflow.saveToDatabase: %s" %
                                  (self._tPRecord.getId, e), exc_info=True)
            raise
        else:
            try:
                self._tPRecord.errorNote = "OK"
                if not partiallySubmited:
                    self._tPRecord.setStatus(TPStatus.RUNNING)
                else:
                    self._tPRecord.setStatus(TPStatus.PARTIALLY_SUBMITTED)
                resultsFolder                 = remoteMachine.resultsPath % (self._tPRecord.getAllocation.name.lower(),
                                                                             tpId)
                self._tPRecord.resultFileName = os.path.basename('%s.zip' % resultsFolder)
            except peewee.IntegrityError:
                raise
