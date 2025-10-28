# ======================================================================================================================
##
# @file         remotemachine/_karolina.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        IT4Innovations Karolina cluster.
#
# @version      1.3
#
# @date         03 November  2021 (created) \n
#               01 August    2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

# ----------------------------------------------------------------------------------------------------------------------
# ================================== The IT4Innovations Karolina Cluster Class =========================================
# ----------------------------------------------------------------------------------------------------------------------

from remotemachine import RemoteMachine, rsync
from common import JobStatus, TPStatus, HpcStates
import exceptions

import logging
import fabric
import fabric.exceptions
import os
from   string import Template
from   pathlib import Path

## Karolina class.
#  This is a subclass of the RemoteMachine class.
#  @param [in]  RemoteMachine     Parent class.
class Karolina(RemoteMachine):

    ## @var logger
    #  Class attribute.
    logger   = logging.getLogger(__name__)

# ----------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------- Getters and Setters --------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------

    ## Getter of the local home path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local home path.
    @property
    def localHomePath(self):
        return (Template(self._homePathTemplate).substitute(adminName = self.adminName))

    ## Getter of the local work path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local work path.
    @property
    def localWorkPath(self):
        return (Template(self._workPathTemplate).substitute(adminName = self.adminName))

    ## Getter of the remote user's work path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Remote work path.
    @property
    def remoteWorkPath(self):
        return (Template(self._remoteUserPathTemplate).substitute(adminName = self.adminName,
                                                                  userName  = self.userName))

    ## Getter of the remote scratch path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Remote scratch path.
    @property
    def remoteScratchPath(self):
        return (Template(self._remoteScratchPathTemplate).substitute(userName = self.userName))

    ## Getter of the remote path where the results are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Path to the results stored remotely.
    @property
    def resultsPath(self):
        return (os.path.join((Template(self._remoteScratchPathTemplate).substitute(userName = self.userName)),
                             "results"))

    ## Getter of the remote path where the submission job scripts are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Path to the results stored remotely.
    @property
    def jobScriptsPath(self):
        return (os.path.join((Template(self._remoteUserPathTemplate).substitute(adminName = self.adminName,
                                                                                userName  = self.userName)),
                             "job_scripts"))

    ## Getter of the remote path where program binaries are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Binaries locations.
    @property
    def programsPath(self):
        return (Template(self._programsPath).substitute(adminName = self.adminName))

    ## Getter of the local SSH key file path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  SSH key file path.
    @property
    def sshKeyFilePath(self):
        return (Template(self._sshKeyFilePath).substitute(adminName = self.adminName))

    ## The initialization method of the class.
    #  @param           self                    The object pointer.
    #  @param   [in]    treatmentPlanRecord     (*PeeWee object*) - Treatment plan database object.
    #  @param   [in]    userName                (*string*) - User name (login).
    def __init__(self, treatmentPlanRecord, userName):
# ----------------------------------------------------------------------------------------------------------------------
        self._tpRecord                  = treatmentPlanRecord
        self._userName                  = userName
        self._maxSubmittedJobs          = 100 # Maximum number of jobs in queues per user
        # Set class variables
        self._name                      = treatmentPlanRecord.hpc.name
        self._adminName                 = 'icudova'
        self._remote                    = treatmentPlanRecord.hpc.hostname
        # Set specific remote paths
        self._remoteUserPathTemplate    = '/home/$adminName/dispatcher/$userName/tp_%d'
        # Fill in the project name and tp id
        self._remoteScratchPathTemplate = '/scratch/project/%s/k-Dispatch/$userName/tp_%d'
        self._programsPath              = '/home/$adminName/dispatcher/programs'
        self._sshKeyFilePath            = '/home/$adminName/.ssh/id_rsa'
        self._jobSubmit                 = 'sbatch --parsable'
        self._jobDependency             = '--dependency=afterok'
        self._jobAlter                  = 'scontrol update JobId=%s dependency='
        self._jobDeletion               = 'scancel'
        self._jobStat                   = 'sacct -X --format=state,Reason,elapsed,NNodes,ExitCode,comment -j'
        self._modulesLoadCmd            = 'ml'
        self._jobIdSuffix               = ''
        self._jobScriptHeader           = '''#!/bin/bash
#SBATCH -p {{ queue }}
#SBATCH -A {{ project }}
#SBATCH -N {{ nodes }}
{% if gpus != "" %}
#SBATCH -G {{ gpus }}
{% endif %}
#SBATCH -t {{ walltime }}
#SBATCH -J {{ job_name }}
#SBATCH -e {{ results_path }}/{{ job_name }}.err
#SBATCH -o {{ results_path }}/{{ job_name }}.log

cd $SLURM_SUBMIT_DIR'''


        # Set Fabric's environment
        self.connectionParams['host'] = '%s@%s' % (self._adminName, self._remote)
        self.connectionParams['username'] = self._userName
        self.connectionParams['user'] = self._userName
        self.connectionParams['key_filename'] = Template(self._sshKeyFilePath).substitute(adminName=self._adminName)
        self.connectionParams['warn_only'] = True
        self.connectionParams['use_ssh_config'] = True

        # Instantiate a Connection object with the connection parameters
        self.connection = fabric.Connection(**self.connectionParams)

        # Check the existence of SSH keys
        if not Path(Template(self._sshKeyFilePath).substitute(adminName=self._adminName)).is_file():
            self._tpRecord.setStatus(TPStatus.NEW)
            self._tpRecord.errorNote = "Missing keys for selected HPC."
            self._tpRecord.incRestartsNumber()
            self._tpRecord.hpc.setStatus(HpcStates.DOWN)
            self.logger.warning("HPC[%s]: Missing SSH keys. HPC going to DOWN." % self._tpRecord.hpc.name)
            raise RemoteMachine.RemoteMachineException(RemoteMachine.Errors.SSHKEY_ERR.value)

        # Try to connect to the cluster
        self.tryConnection()

    ## Requests a remote job's status and parses the output.
    #
    #  Taken from the section 11.9, "Job Exit Codes", on page 984 of the PBS Professional Administrator’s Guide.
    #  @param   self    The object pointer.
    #  @param   [in]    remoteId    (*int*) - Id of the job on the remote machine.
    #  @rtype   tuple
    #  @return  Tuple of *JobStatus enumeration class* item, *float* (consumed core hours), *float* walltime,
    #           and *string* (comment).
    def getJobStatus(self, remoteId):
# ----------------------------------------------------------------------------------------------------------------------
        self.logger.debug("Get status for remote id %s" % remoteId)

        jobHistory = {}  # convert fabric string into dictionary
        with self.connection.hide('running', 'stdout', 'stderr'):
            # each line in fabric string is ended by \r\n
            string = self.connection.run('%s %s' % (self.jobStatCmd, remoteId)).rsplit("\r\n")
            try:
                #      State                 Reason    CPUTime   NNodes ExitCode        Comment
                # ---------- ---------------------- ---------- -------- -------- --------------
                #     FAILED                   None   00:01:48        1      1:0
                headers = string[0].split()
                data = string[2].split()
                for header, value in zip(headers, data):
                    jobHistory[header.lower()] = value
            except Exception as e:  # some of the lines do not meet the rule key = value
                self.logger.warning("[TP ID - %d]: Job (%s) reported '%s'" % (self._tpRecord.id, remoteId, str(e)))

        status = jobHistory.get('state')
        # Job not yet accounted for, should be by the next run, set as QUEUED
        if (status == 'PENDING' and 'Dependency' not in jobHistory.get('reason')) \
                or status == 'REQUEUED' \
                or status is None:
            status = JobStatus.QUEUED
        elif status in ['RUNNING', 'COMPLETING']:
            status = JobStatus.RUNNING
        elif status == 'COMPLETED':
            status = JobStatus.COMPLETE
        elif status == 'PENDING' and 'Dependency' in jobHistory.get('reason'):
            status = JobStatus.HOLD
        elif 'CANCELLED' in status:  # There are strings like CANCELLED+
            status = JobStatus.DELETED
        elif status in ['FAILED', 'SIGNALING', 'NODE_FAIL', 'OUT_OF_MEMORY', 'PREEMPTED', 'TIMEOUT']:
            status = JobStatus.ERROR

        # consumed node hours
        walltime = self._readWallTime(jobHistory.get('elapsed'))  # walltime in hours
        nodes = float(jobHistory.get('nnodes'))
        consumedNodeHours = nodes * walltime * self._tpRecord.hpc.normalizationFactor

        comment = jobHistory.get('comment')

        return (status, consumedNodeHours, walltime, comment)


    ## Calculates wall time from string.
    #
    #  @param   self    The object pointer.
    #  @param   [in]    wallTime    (*string*) - WallTime as a string 'D-HH:MM:SS'/'HH:MM:SS'/'MM:SS'
    #  @rtype   float
    #  @return  Consumed computational time.
    def _readWallTime(self, wallTime):
        if wallTime is None:
            return(0.0)
        parts = wallTime.split('-')
        days = 0.0
        if len(parts) > 1:
            days = float(parts[0])
            parts = [parts[1]]
        parts = parts[0].split(':')
        hours = 0.0
        if len(parts) == 3:
            hours = float(parts[0])
            parts = parts[1:]
        minutes = float(parts[0])
        seconds = float(parts[1])

        wallTime = days * 24 + hours + minutes / 60 + seconds / 3600  # in hours
        return(wallTime)


    ## Uploads a file to a remote machine.
    #  @param   self    The object pointer.
    #  @param   [in]    localFilePath   (*string*) - Local path to the file (including) on k-Dispatch.
    #  @param   [in]    remoteFilePath  (*string*) - Remote path to the file (including).
    def uploadFile(self, localFilePath, remoteFilePath):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            with self.connection.hide('running', 'stdout', 'stderr'):
                result = self.connection.run('mkdir -p %s' % remoteFilePath, timeout=2*60)  # 2 minutes
                if result.failed:
                    raise RemoteMachine.RemoteMachineException("[TP ID = %d]: Folder could not be created on the remote site."
                                                         % self._tpRecord.getId)

                try:
                    # fcp.rsync_project(remote_dir   = remoteFilePath,
                    #                   local_dir    = localFilePath,
                    #                   default_opts = '-azvP',
                    #                   ssh_opts     = '-o StrictHostKeyChecking=no')
                    rsync(c=self.connection,
                          source=localFilePath,
                          target=remoteFilePath,
                          strict_host_keys=False,
                          rsync_opts='-azvP')
                except fabric.exceptions.GroupException:
                    raise RemoteMachine.RemoteMachineException("[TP ID = %d]: Planning file failed to be transferred to "
                                                         "remote." % self._tpRecord.getId)
                else:
                    pass
                    # We need to store this file locally as long as the treatment plan is really submitted
                    # Delete the file from the temporary folder on the local disk
                    #result = fabric.api.local('rm %s' % localFilePath)
                    #if result.failed:
                    #    raise fabric.exceptions.NetworkError("[TP ID = %d]: Planning file was not deleted from the "
                    #                                         "local disk." % self._tpRecord.getId)
        except Exception as e:
            raise e

    ## Downloads the result file from a remote machine.
    #  Target result folder is zipped and then downloaded.
    #  @param   self    The object pointer.
    def downloadFile(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            self.logger.info("Downloading the result file (TP ID: %d) ..." % self._tpRecord.getId)
            if self._tpRecord.resultFileName is None:
                self.logger.error("[TP ID = %d]: Result file is not specified. Could not be downloaded."
                                  % self._tpRecord.getId)
            else:
                with self.connection.hide('running', 'stdout', 'stderr'):
                    # Add TP ID to paths
                    resultFolderPath  = self.resultsPath       % (self._tpRecord.getAllocation.name.lower(),
                                                                  self._tpRecord.getId)
                    remoteScratchPath = self.remoteScratchPath % (self._tpRecord.getAllocation.name.lower(),
                                                                  self._tpRecord.getId)
                    # Zip the results folder and store the file into the remote path
                    result = self.connection.run('zip -rj %s %s' % (os.path.join(remoteScratchPath,
                                                                            self._tpRecord.resultFileName),
                                                                resultFolderPath),
                                            timeout=5*60) # 5 minutes
                    if result.failed:
                        self.logger.error('[TP ID = %d]: Result file could not be zipped (%d).'
                                          % (self._tpRecord.getId, result.return_code))
                        raise Exception("[TP ID = %d]: Result file could not be zipped." % self._tpRecord.getId)
                    else:
                        self.logger.info('[TP ID = %d]: Zip and download: %s' % (self._tpRecord.getId, result.succeeded))
                    # Download the zipped file
                    self.connection.local('mkdir -p %s' % self._tpRecord.baseFolderPath)
                try:
                    result = rsync(c=self.connection,
                                  source=os.path.join(remoteScratchPath,
                                                      self._tpRecord.resultFileName),
                                  target=os.path.join(self._tpRecord.baseFolderPath,
                                                      self._tpRecord.resultFileName),
                                  strict_host_keys=False,
                                  rsync_opts='-azvP')
                    if result.failed:
                        self.logger.error('[TP ID = %d]: Result file download crashed (%d).'
                                          % (self._tpRecord.getId, result.return_code))
                        raise Exception("[TP ID = %d]: Result file download crashed." % self._tpRecord.getId)
                except:
                    raise
                else:
                    self.logger.debug('[TP ID = %d]: Result file downloaded.' % self._tpRecord.getId)
                    print("Result file downloaded", self._tpRecord.getId)
        except (fabric.exceptions.GroupException, Exception) as e:
            raise e


    ## Submits a remote job to a computational queue.
    #  @param           self    The object pointer.
    #  @param   [in]    scriptName     (*string*) - Name of the file (excluding its path).
    #  @param   [in]    predecessors   (*list*)   - List of strings, i.e., preceding job IDs.
    #  @rtype   string
    #  @return  Remote job identifier.
    #  @throw   Exception. When job submission fails.
    def submitJob(self, scriptName, predecessors):
# ----------------------------------------------------------------------------------------------------------------------
        jobId = None
        if predecessors is None:
            jobId = self.connection.run('%s %s/%s' % (self.jobSubmitCmd, self.jobScriptsPath % self._tpRecord.getId,
                                                 scriptName),
                                   timeout=2*60)  # 2 minutes
        elif type(predecessors) is list:
            dependString = ""
            for p in predecessors:
                dependString += ":%s" % p #.jobID
            jobId = self.connection.run('%s %s%s %s' % (self.jobSubmitCmd,
                                                   self.jobDependencyCmd,
                                                   dependString,
                                                   os.path.join(self.jobScriptsPath % self._tpRecord.getId,
                                                                scriptName)),
                                   timeout=2*60)  # 2 minutes
        else: # just a single predecessor
            jobId = self.connection.run('%s %s%s %s' % (self.jobSubmitCmd,
                                                   self.jobDependencyCmd,
                                                   ":%s" % predecessors,
                                                   os.path.join(self.jobScriptsPath % self._tpRecord.getId,
                                                                scriptName)),
                                   timeout=2*60)  # 2 minutes
        # Parse jobId
        try:
            if not jobId.isdigit():  # Test the string contains only numbers
                raise Exception
        except (ValueError, Exception):
            self._tpRecord.setStatus(TPStatus.ERROR)
            self._tpRecord.errorNote = jobId
            raise RemoteMachine.RemoteMachineException(RemoteMachine.Errors.SUBMISSION_ABORT.value)
        else:
            return(jobId)

    ## Alters (restarts) the submitted job and returns its new remote ID.
    #  qalter does not return anything. PBS ID remains.
    #  @param           self    The object pointer.
    #  @param   [in]    remoteId       (*string*) - Remote ID of the altered job.
    #  @param   [in]    predecessors   (*string* | *list*) - List of strings, i.e., preceding job IDs.
    #                                   May be None.
    def restartJob(self, remoteId, predecessors):
# ----------------------------------------------------------------------------------------------------------------------
        if predecessors is None:
            self.connection.run('%s""' % (self.jobAlterCmd % remoteId))

        elif type(predecessors) is list:
            dependString = "afterok"
            for p in predecessors:
                dependString += ":%s" % p
            self.connection.run('%s%s' % (self.jobAlterCmd % remoteId,
                                     dependString))
        else:  # just a single predecessor
            self.connection.run('%safterok:%s' % (self.jobAlterCmd % remoteId,
                                             predecessors))


    ## Cancels the remote job or jobs.
    #  @param           self            The object pointer.
    #  @param   [in]    remoteIds       (*string* | *list*) - A single remote job ID (string) or a list of strings as a
    #  list of job IDs to be cancelled.
    def cancelJob(self, remoteIds):
# ----------------------------------------------------------------------------------------------------------------------
        try:  # try to cancel them
            pbsIdString = ''
            if type(remoteIds) is list:
                for id in remoteIds:
                    pbsIdString = '%s %s ' % (pbsIdString, id)
            else:
                pbsIdString = remoteIds

            with self.connection.hide('running', 'stdout', 'stderr'):
                self.connection.run('%s %s' % (self.jobDeleteCmd, pbsIdString),
                               timeout=2 * 60)  # 2 minutes
        except:  # Meantime, job could have finished or they have not been submitted.
            pass  # We do not want to receive errors like this.

    ## Cleans remote disk space.
    #  @param   self    The object pointer.
    def cleanRemoteSpace(self):
# ----------------------------------------------------------------------------------------------------------------------
        remoteHomePath    = self.remoteWorkPath    % self._tpRecord.getId
        remoteScratchPath = self.remoteScratchPath % (self._tpRecord.getAllocation.name.lower(),
                                                      self._tpRecord.getId)

        with self.connection.hide('running', 'stdout', 'stderr', 'warnings'), \
             self.connection.settings(warn_only=True): # avoid abortion
            resultHome    = self.connection.run('rm -r %s' % remoteHomePath, timeout=2*60)  # 2 minutes
            resultScratch = self.connection.run('rm -r %s' % remoteScratchPath, timeout=2*60)  # 2 minutes

        if resultHome.failed and resultScratch.failed and not self._tpRecord.remoteCleaned:
            self.logger.debug("[TP ID = %d]: Remote home space has been cleaned." % self._tpRecord.getId)
            self._tpRecord.remoteCleaned = True
        elif resultHome.failed or resultScratch.failed:
            self.logger.info("[TP ID = %d]: Remote space could not been cleaned again. "
                             "Home already cleaned: %s. Scratch already cleaned: %s."
                             % (self._tpRecord.getId, resultHome.failed, resultScratch.failed))

    ## Creates folders for results, planning file and submission scripts on the remote machine.
    #  These folders are located under the dispatcher/\<user\>/tp_\<tpID\>/ folder.
    #  @param self The object pointer.
    #  @throw fabric.exceptions.NetworkError Network error (SSH).
    def createFoldersOnRemoteMachine(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            if self.connectionParams['machine_name'] == 'mock':
                raise exceptions.MockException
            with self.connection.hide('running', 'stdout', 'stderr'):
                resultPath = self.resultsPath       % (self._tpRecord.getAllocation.name.lower(), self._tpRecord.getId)
                planPath   = self.remoteScratchPath % (self._tpRecord.getAllocation.name.lower(), self._tpRecord.getId)
                scriptPath = self.jobScriptsPath    % self._tpRecord.getId

                res = self.connection.run('mkdir -p %s' % resultPath, timeout=2*60)  # 2 minutes
                if res.failed:
                    raise fabric.exceptions.GroupException
                res = self.connection.run('mkdir -p %s' % planPath, timeout=2*60)  # 2 minutes
                if res.failed:
                    raise fabric.exceptions.GroupException
                res = self.connection.run('mkdir -p %s' % scriptPath, timeout=2*60)  # 2 minutes
                if res.failed:
                    raise fabric.exceptions.GroupException
        except exceptions.MockException:
            pass
        except Exception as e:
            raise e

    ## Function returns information of how many jobs are currently in the queues and what is the maximum number of
    #  submitted jobs.
    #  @param self The object pointer.
    #  @rtype tuple
    #  @return A tuple of a number of currently submitted jobs, and the maximum number of jobs that can be submitted.
    #  @throw fabric.exceptions.NetworkError Network error (SSH).
    def getSubmittedJobsLimits(self):
        try:
            with self.connection.hide('running', 'stdout', 'stderr'):
                submittedJobs = self.connection.run("squeue -u $USER | wc -l")
            return(int(submittedJobs), self._maxSubmittedJobs)
        except:
            # In case of error number of submitted jobs are not known
            # This prevents submitting new jobs to cluster - no space
            return(self._maxSubmittedJobs, self._maxSubmittedJobs)
