# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         dispatch_and_transfer.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Dispatch and Transfer module. It provides a secure connection with remote computational machines, file
#               transfers and updates database records.
#
# @version      1.3
#
# @date         06 November  2017 (created) \n
#               24 June      2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================


import database.models as db
import database.views as dbv
import exceptions
from   common               import * # Enumerations
from   dependencygraph      import DependencyGraph
from   mediumparameters     import MediumParameters
from   performancecollector import PerformanceCollector
from   remotemachine        import RemoteMachine

import datetime      # Timestamps generating
import peewee
#import fabric.contrib.project as fcp
import fabric
import fabric.exceptions
import h5py
import os
import logging
import functools
import operator
from   pathlib import Path
import sys

## Provides a secure connection with remote machines.
#
#  @class DispatchAndTransfer
#
#  This module provides a secure connection with remote machines in order to provide file transfers, tasks dispatch and
#  states updates. It provides two public methods - process and update.
#  **process method** is called when a computational request has been created. Treatment planning file is parsed, 
#  task graph is composed, job scripts are generated and submitted to the computational queues on remote machines.
#  **update method** is called when updates of tasks states are required.
#  This class is able to update records in the database and establish connections with remote machines.
class DispatchAndTransfer:
    
    ## Init function of the Dispatch&Transfer class.
    #  @param           self                  The object pointer.
    #  @param [in,out]  treatmentPlanRecord   Pointer to the *treatmentPlan object* (database model). 
    def __init__(self, treatmentPlanRecord):
        ## Logger handler
        self.logger = logging.getLogger(__name__)

        # ------------------------------------------ Member variables --------------------------------------------------

        ## @var _tpRecord
        #  Treatment Plan database record object.
        self._tpRecord         = treatmentPlanRecord

        ## @var _mediumParameters
        #  Specific MediumParameters class
        self._mediumParameters = None

        ## @var _dependencyGraph
        #  Dependency Graph class object.
        self._dependencyGraph  = None

        ## @var _remoteMachine
        #  RemoteMachine class object.
        self._remoteMachine  = None

        # -------------------- Set machine environment for TP that is being calculated ---------------------------------
        new        = db.TreatmentPlanState.get(db.TreatmentPlanState.name == TPStatus.NEW.name)
        processing = db.TreatmentPlanState.get(db.TreatmentPlanState.name == TPStatus.PROCESSING.name)
        if self._tpRecord.status != new and self._tpRecord.status != processing and self._tpRecord.allocation is not None:
            self._setRemoteMachine() # uses tpRecord.hpc to set it

    # ========================================== Public methods, getters and setters ===================================

    ## Getter of the treatment plan record.
    #  @param   self The object pointer.
    #  @rtype   BaseModel
    #  @return  Treatment Plan database model.
    @property
    def tpRecord(self):
        return(self._tpRecord)

    ## Getter of the RemoteMachine object.
    #  @param  self The object pointer.
    #  @rtype  RemoteMachine
    #  @return Particular instance of the RemoteMachine object.
    @property
    def remoteMachine(self):
        return(self._remoteMachine)

    ## Setter of the remote machine object.
    #  @param           self The object pointer.
    #  @param [in,out]  machine (*RemoteMachine*) - Instance of the RemoteMachine object.
    @remoteMachine.setter
    def remoteMachine(self, machine):
        self._remoteMachine = machine

    ## Provides a treatment planning file parsing, task graph creation, and job scripts generation and submission.
    #
    #  @param self The object pointer.
    #  @throw IOError                           Error while working with HDF5 file.
    #  @throw KeyError                          Error in setting Fabric environment.
    #  @throw peewee.DoesNotExist               Error in searching for database models. 
    #  @throw fabric.exceptions.GroupException  Error in SSH connection.
    #  @throw peewee.IntegrityError             Instance in the database could not be created or updated.
    #  @throw Exception                         Other exceptions.
    def process(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # parse the planning file and read medium parameters
            self._mediumParameters = MediumParameters.factory(os.path.join(self._tpRecord.baseFolderPath,
                                                                           self._tpRecord.planFileName))
            self._mediumParameters()
            self._tpRecord.typeName = self._mediumParameters.workflowName

            #candidates = [self._tpRecord.allocation] # Uz neplati, allocation nejde nastavit uzivatelem - je to interni vec pro sledovani uloh, kde bezi
            #if self._tpRecord.allocation is None:
            candidates = self._chooseCandidateAllocations()
            self._createDependencyGraph(candidates) # raises Exception
            self._setRemoteMachine() # raises KeyError
            self._dependencyGraph.print()
            self.remoteMachine.createFoldersOnRemoteMachine() # raises fabric.exceptions.GroupException
            # raises IOError, fabric.exceptions.GroupException
            self._dependencyGraph.generateJobScripts(self._mediumParameters, self.remoteMachine)
            # raises peewee.IntegrityError
            self._dependencyGraph.saveToDatabase(self._mediumParameters, self.remoteMachine)
        except MediumParameters.MediumParameterException as e:
            self._tpRecord.errorNote = e.message
            self._tpRecord.setStatus(JobStatus.ERROR)
            self.logger.warning("[TP ID = %d]: %s." % (self._tpRecord.id, e.message))
        except IOError as e: # Error while working with HDF5 file
            self.logger.exception("IO Error in dispatchAndTransfer.process: %s" % e, exc_info=True)
        except KeyError as e:
            self.logger.exception("Key Error in dispatchAndTransfer.process: %s" % e, exc_info=True)
        except peewee.DoesNotExist as e:
            self.logger.exception("BaseModel Error in dispatchAndTransfer.process: %s" % e, exc_info=True)
        except fabric.exceptions.GroupException as e:
            self.logger.exception("Network Error in dispatchAndTransfer.process: %s" % e, exc_info=True)
        except peewee.IntegrityError as e:
            self.logger.exception("Integrity Error in dispatchAndTransfer.process: %s" % e, exc_info=True)
        except Exception as e:
            self.logger.exception("Exception in dispatchAndTransfer.process: %s" % e, exc_info=True)
        else:
            self.logger.debug("dispatchAndTransfer.process finished successfully")
        finally:
            self.logger.debug("dispatchAndTransfer.process finished")
    
    ## Updates states of not completed treatment plans and their jobs. 
    #
    #  Moreover, frozen jobs can be detected and restarted.  
    #  @param self The object pointer.
    #  @throw peewee.IntegrityError Instance in the database could not be created or updated.
    #  @throw peewee.DoesNotExist   Error in searching for database models. 
    #  @throw Exception             Other exceptions.
    def update(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # get all jobs
            jobs = db.Job.select().where(db.Job.treatment_plan_id == self._tpRecord.getId).order_by(db.Job.id)
            
            # if TP is completed - no need to go job by job
            bCompleted = False

            if self._tpRecord.restartsNumber == 0: # TP was not restarted
                tmp = jobs.select().where(db.Job.status == db.JobState.get(db.JobState.name == JobStatus.COMPLETE.name))
                # count complete jobs
                if len(tmp) != 0 and len(tmp) == len(jobs):
                    # download the result file and change TP status                        
                    bCompleted = True
                    
            if not bCompleted:
                bCompleted = True # if there is a job that is not completed, this flag will be set to False again
                # go through all jobs within the TP - cannot iterate over objects and modify them! (destroys db cursor)
                for iJob in range(len(jobs)):
                    # connect to the cluster and update status
                    if not jobs[iJob].isStatus(JobStatus.COMPLETE):
                        bCompleted = False
                        if jobs[iJob].isStatus(JobStatus.ERROR):
                            # this job could have been restarted - check it
                            self.logger.debug('[Job ID: %d] job is ERROR in DB, check Restarted Jobs table'
                                              % jobs[iJob].id)
                            query = db.RestartedJobs.select().where(db.RestartedJobs.old_job == jobs[iJob])
                            if not query.exists(): # restart the job
                                self.logger.debug('[Job ID: %d] Record in Restarted Jobs does not exist -> restart'
                                                  % jobs[iJob].id)
                                # Test - can this job (chain) be restarted?
                                if self._tpRecord.restartsNumber <= self._tpRecord.maxRestarts:
                                    self._restart(jobs[iJob])
                                    self._tpRecord.incRestartsNumber()
                                else:
                                    with db.psqlDB.atomic():
                                        self._tpRecord.setStatus(TPStatus.ERROR)
                                        self._tpRecord.errorNote = "Too many restarts attempts."
                                        self._tpRecord.save()
                                    # update the billing info in the database
                                    self.updateAllocationAndBilledCoreHours()
                        elif jobs[iJob].isStatus(JobStatus.FAILED):
                            pass # do nothing - this job has been restarted and is no more monitored
                        elif jobs[iJob].isStatus(JobStatus.HOLD):
                            # predecessors finished too early -> alter the job
                            # get predecessors and check whether they all completed
                            allPreds       = dbv.JobView.select().where(dbv.JobView.job_id == jobs[iJob].id)
                            completedPreds = allPreds.select().where(dbv.JobView.predecessor_state
                                                                     == JobStatus.COMPLETE.name)

                            if len(allPreds) > 0 and len(completedPreds) > 0 and len(allPreds) == len(completedPreds):
                                try:
                                    # removes the dependency (possibly faster execution) + modify job record
                                    self.remoteMachine.restartJob(jobs[iJob].pbsId, None)
                                except fabric.exceptions.GroupException as e:
                                    jobs[iJob].errorMsg = e.result
                                    jobs[iJob].setStatus(JobStatus.ERROR) # enable the task to be restarted
                                    jobs[iJob].save()
                                    raise e
                                else:
                                    self.logger.debug("[Job ID: %d] Job has been altered." % jobs[iJob].id)
                                    jobs[iJob].save()
                        # status is not error/failed -> check the status
                        if not jobs[iJob].isStatus(JobStatus.ERROR) and \
                                not jobs[iJob].isStatus(JobStatus.FAILED) and \
                                not jobs[iJob].isStatus(JobStatus.TO_SUBMIT) and \
                                jobs[iJob].pbs_id is not None:
                        #else:
                            self.logger.debug('[Job ID: %d] job is NOT ERROR in DB.' % jobs[iJob].id)
                            bCompleted  = False # TP is still being computed
                            # connect to the cluster, update status and calculate consumed core hours
                            actualState, coreHoursConsumed, walltime, comment = \
                                self.remoteMachine.getJobStatus(jobs[iJob].pbsId)
                            with db.psqlDB.atomic():
                                if coreHoursConsumed is not None:
                                    jobs[iJob].coreHoursUsed = coreHoursConsumed
                                
                                if actualState is not None and jobs[iJob].getStatus() != actualState: 
                                    jobs[iJob].setStatus(actualState) 

                                # Update performance database
                                if walltime is not None and actualState.name == JobStatus.COMPLETE.name:
                                    collector = PerformanceCollector.factory(self._tpRecord.typeName)
                                    # Not all workflows store performance data
                                    if collector is not None:
                                        collector.updateRecord(jobs[iJob], walltime)

                                if comment is not None:
                                    jobs[iJob].errorMsg = str(comment)
                                
                            # PREPARED for the future implementation
                            # log files need to be parsed and frozen jobs are detected from this and time stamps
                            # check the job is not frozen
                            #if (jobs[iJob].update_time_stamp - jobs[iJob].last_change_time_stamp) \
                            #    > datetime.timedelta(minutes = jobs[iJob].time_stamp_threshold):
                            #    if self._tpRecord.restarts_number < self._tpRecord.max_restarts:
                            #        self._restart(job[iJob]) # frozen job needs to be restarted
                            #        self._tpRecord.restarts_number = self._tpRecord.restarts_number + 1
            if bCompleted:
                with db.psqlDB.atomic():
                    self._tpRecord.setStatus(TPStatus.COMPLETE)
                # update the billing info in the database
                self.updateAllocationAndBilledCoreHours()

            jobStates = [j.getStatus().name for j in jobs]  # statuses of jobs within the TP
            if self._tpRecord.restartsNumber >= self._tpRecord.maxRestarts and JobStatus.ERROR.name in jobStates:
                with db.psqlDB.atomic():
                    self._tpRecord.setStatus(TPStatus.ERROR)
                    self._tpRecord.errorNote = "Inner job repeating to fail. Too many restart attempts."
                    self._tpRecord.save()
                # update the billing info in the database
                self.updateAllocationAndBilledCoreHours() # for sure
                                
        except peewee.DoesNotExist as e:
            self.logger.exception("[TP ID: %d] BaseModel Error in dispatchAndTransfer.update: %s"
                                  % (self._tpRecord.id, e), exc_info=True)
        except peewee.IntegrityError as e:
            self.logger.exception("[TP ID: %d] Integrity Error in dispatchAndTransfer.update: %s"
                                  % (self._tpRecord.id, e), exc_info=True)
        except fabric.exceptions.GroupException as e:
            self.logger.exception("[TP ID: %d] Fabric Error in dispatchAndTransfer.update: %s"
                                  % (self._tpRecord.id, e), exc_info=True)
        except Exception as e:                 
            self.logger.exception("[TP ID: %d] Exception in dispatchAndTransfer.update: %s"
                                  % (self._tpRecord.id, e), exc_info=True)
        else:
            self.logger.debug("[TP ID: %d] dispatchAndTransfer.update finished successfully"
                              % self._tpRecord.id)
        finally:  
            try:
                 with db.psqlDB.atomic():
                    self._tpRecord.updateProgress()
            except peewee.IntegrityError as e:
                self.logger.exception("[TP ID: %d] Integrity Error in dispatchAndTransfer.process: %s"
                                      % (self._tpRecord.id, e), exc_info=True)
            except Exception as e:
                self.logger.exception("[TP ID: %d] Exception in dispatchAndTransfer.process: %s"
                                      % (self._tpRecord.id, e), exc_info=True)
            self.logger.debug("[TP ID: %d] dispatchAndTransfer.update finished"
                              % self._tpRecord.id)
    
    ## Enables user requested jobs cancellation. 
    #
    #  The whole workflow (task graph of the treatment plan) in cancelled, its jobs's states are updated and 
    #  consumed core hours are calculated.
    #  @param self The object pointer.
    #  @throw peewee.DoesNotExist   Error in searching for database models. 
    #  @throw peewee.IntegrityError Instance in the database could not be created or updated.
    #  @throw Exception             Other exceptions.
    def cancelAndUpdate(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # Get all jobs - some of them may be in queues, running, completed, ...
            jobs = db.Job.select().where(db.Job.treatment_plan_id == self._tpRecord.getId).order_by(db.Job.id)
            # If there are no jobs, the treatment plan has not been even planned
            if len(jobs) == 0:
                with db.psqlDB.atomic():
                    self._tpRecord.setStatus(TPStatus.DELETED)
            else:
                # Get jobs' submission IDs (of already submitted jobs) and cancel them
                jobIds = [job.pbsId for job in jobs if job.pbsId is not None]
                self.remoteMachine.cancelJob(jobIds)
                for job in jobs:
                    actualState, coreHoursConsumed, walltime, comment = \
                        self.remoteMachine.getJobStatus(job.pbsId)
                    with db.psqlDB.atomic():
                        if coreHoursConsumed is not None:
                            job.coreHoursUsed = coreHoursConsumed

                        if actualState is not None and job.getStatus() != actualState:
                            job.setStatus(actualState)

                        # Update k-Wave scaling
                        if walltime is not None and actualState.name == db.JobState.get(db.JobState.name ==
                                                                                        JobStatus.COMPLETE.name):
                            with db.psqlDB.atomic():
                                rec = db.KWaveScaling.get(db.KWaveScaling.job == job)
                                rec.setTimestep(walltime)

                        if comment is not None:
                            job.errorMsg = str(comment)

                # Are there any jobs that have not been deleted yet? (It takes a while to cancel a job on a remote
                # machine, the change can become evident in the next monitoring cycle).
                clauses = [(dbv.JobView.job_state == JobStatus.QUEUED.name),
                           (dbv.JobView.job_state == JobStatus.RUNNING.name),
                           (dbv.JobView.job_state == JobStatus.HOLD.name),]
                activeJobs = dbv.JobView.select().where(dbv.JobView.tp_id == self._tpRecord.getId,
                                                       functools.reduce(operator.or_, clauses))

                if len(activeJobs) == 0:
                    # now we can change the TP status to DELETED
                    with db.psqlDB.atomic():
                        self._tpRecord.setStatus(TPStatus.DELETED)
                        # Update the billing info in the database
                        self.updateAllocationAndBilledCoreHours()
                        # Although the treatment plan calculation was stopped, we want to have a complete information
                        # about the calculation progress.
                        self._tpRecord.updateProgress()
                    # try to clean the remote space
                    if not self._tpRecord.remoteCleaned:
                        self.remoteMachine.cleanRemoteSpace()
            
        except peewee.DoesNotExist as e:
            self.logger.error("[TP %d]: BaseModel Error in dispatchAndTransfer.cancel: %s" % (self._tpRecord.id, e),
                              exc_info=True)
        except peewee.IntegrityError as e:
            self.logger.error("[TP %d]: Integrity Error in dispatchAndTransfer.cancel: %s" % (self._tpRecord.id, e),
                              exc_info=True)
        except Exception as e:           
            self.logger.error("[TP %d]: Exception in dispatchAndTransfer.cancel: %s" % (self._tpRecord.id, e),
                              exc_info=True)
        else:
            self.logger.debug("[TP %d]: dispatchAndTransfer.cancel finished successfully" % self._tpRecord.id)
    
    ## Downloads the result file and frees the remote disk space after the calculation.
    #
    #  Checks whether the treatment plan's result file has been downloaded. If not, it downloads the file.
    #  Then, it cleans the remote space (i.e. remove recursively the whole folder of the corresponding treatment plan).
    #  @param self The object pointer.
    #  @throw Exception Error in downloading the result file or cleaning the remote space.
    def downloadAndCleanRemote(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            if self._tpRecord.typeName == 'mock':
                self._tpRecord.remoteCleaned = True
                raise exceptions.MockException
            # It does not matter what is the status of TP, delete its input file from local storage
            try:
                os.remove(os.path.join(self._tpRecord.baseFolderPath, self._tpRecord.planFileName))
            except Exception:
                pass # die silently

            # TP may be in ERROR and logs are tried to be downloaded.
            # If TP was in ERROR before its remote execution, resultFileName would be None.
            if self._tpRecord.resultFileName is None:
                self._tpRecord.remoteCleaned = True
            else:
                # Has the result file already been downloaded?
                downloadedFile = Path(os.path.join(self._tpRecord.baseFolderPath, self._tpRecord.resultFileName))
                if not downloadedFile.is_file(): # The result file has not been downloaded yet.
                    self.remoteMachine.downloadFile() # May raise an exception
                    # The result file has been downloaded, just clean the remote space.
                    # if not self._tpRecord.remoteCleaned:
                    # self.remoteMachine.cleanRemoteSpace()
        except exceptions.MockException:
            pass
        except Exception as e:
            self.logger.error("[TP ID = %d]: A problem occurred when downloading the file or cleaning the remote space."
                              " %s." % (self._tpRecord.getId, e))
            raise
        else:
            # The result file has been downloaded, just clean the remote space.
            if not self._tpRecord.remoteCleaned:
                self.remoteMachine.cleanRemoteSpace()
    
    
    ## Provides counting of billed core hours by jobs and the allocation update.
    #
    #  If a treatment plan's status has been changed to complete, failed or error, this function is called 
    #  to update the billing information in the database.
    #  @param self The object pointer.
    #  @throw Exception Error while updating database records.
    def updateAllocationAndBilledCoreHours(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            # get all TP's jobs
            jobs = db.Job.select().where(db.Job.treatment_plan_id == self._tpRecord.getId).order_by(db.Job.id)
            if len(jobs) != 0:
                for job in jobs:
                    # update billed core hours field at each job    
                    job.countBilledCoreHours()
            # update the allocation
            allocation = self._tpRecord.allocation
            allocation.updateCoreHoursLeft(self._tpRecord.countUsedCoreHours())
        except Exception:
            raise


    ## Tries to submit (execute) all jobs with the TO_SUBMIT status.
    #
    #  @param self The object pointer.
    #  @throw Exception Error while updating database records.
    def completeSubmission(self):
        # ----------------------------------------------------------------------------------------------------------------------
        try:
            # get all TP's TO_SUBMIT jobs
            jobs = db.Job.select().where(db.Job.treatment_plan_id == self._tpRecord.getId,
                                         db.Job.status == db.JobState.get(db.JobState.name == JobStatus.TO_SUBMIT.name))
            hpc = RemoteMachine.factory(self._tpRecord.hpc.name,
                                        self._tpRecord.planner.login,
                                        self._tpRecord)
            submittedJobs, maxJobs = hpc.getSubmittedJobsLimits()
            canBeSubmitted         = maxJobs - submittedJobs
            if len(jobs) != 0 and canBeSubmitted > 0:
                for job in jobs:
                    # Has the job any predecessors?
                    predecessors = []
                    deps = dbv.JobView.select().where(dbv.JobView.job == job.id,
                                                      dbv.JobView.tp == self._tpRecord.id)
                    for depJob in deps:
                        predecessors.append(db.Job.get(db.Job.id == depJob.predecessor_id).pbsId)
                    # Submit the job
                    remoteId = hpc.submitJob(job.file_name, predecessors if predecessors != [] else None)

                    # Update the database record
                    if remoteId is not None: # if None, the job was not submitted
                        job.pbsId = remoteId
                        job.setStatus(JobStatus.QUEUED)

                # Were all TO_SUBMIT jobs submitted? If yes, change the TP status to RUNNING
                jobs = db.Job.select().where(db.Job.treatment_plan_id == self._tpRecord.getId,
                                             db.Job.status == db.JobState.get(
                                                 db.JobState.name == JobStatus.TO_SUBMIT.name))
                if len(jobs) == 0:
                    self._tpRecord.setStatus(TPStatus.RUNNING)
                    self._tpRecord.errorNote = "OK"
        except Exception:
            raise

    # ==================================================== Private methods =================================================
      
    ## Chooses candidate allocation or allocations.
    #
    #  Candidate allocation is such an allocation with non-zero core-hours left and active state.
    #  @param   self The object pointer.
    #  @rtype   list
    #  @return  Empty list or a list of candidate allocations.
    #  @throw   Exception Error in retrieving database records.
    def _chooseCandidateAllocations(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            if self._tpRecord.typeName == 'mock':
                raise exceptions.MockException
            candidates = [] # a list of tuples (allocation ID, HPC ID)
            # Get all available allocations that belong to the group and are active
            groupId = self._tpRecord.planner.group
            # Get allocation IDs together with HPC IDs
            views = dbv.HpcAllocationView.select().where(dbv.HpcAllocationView.group_id == groupId,
                                                         dbv.HpcAllocationView.allocation_state ==
                                                            AllocationStates.ACTIVE.name)
            # pro kazde view - pripoj se ke clusteru: (1) online vs. offline, (2) zjisti kolik je tam hodin
            # pokud online a hodiny > 0, pak pridej do candidates
            # pokud offline, zmen stav HPC v databazi
            # pokud hodiny == 0, zmen stav alokace
            # vrat candidates
            '''if self._tpRecord.hpc is not None:
                if self._tpRecord.hpc.hpc_state.label != HpcStates.RUNNING.name:
                    self._tpRecord.errorNote = "Selected HPC cannot be used because its state is %s." % \
                                               self._tpRecord.hpc.hpc_state
                    self._tpRecord.setStatus(TPStatus.ERROR)
                    raise Exception("Not suitable HPC selected by the user.")
                # Get all active allocations for the selected HPC and group
                views = dbv.HpcAllocationView.select().where(dbv.HpcAllocationView.group_id == groupId,
                                                             dbv.HpcAllocationView.hpc_id == self._tpRecord.hpc,
                                                             dbv.HpcAllocationView.allocation_state ==
                                                                AllocationStates.ACTIVE.name)
            # Check non-zero core hours and expiration
            for a in views:
                if a.checkExpiryCoreHours():
                    candidates.append(db.Allocation.get(db.Allocation.id == a.allocation_id))
            if candidates == []:
                self._tpRecord.errorNote = "No suitable allocation found."
                self._tpRecord.setStatus(TPStatus.ERROR)
                raise Exception("No suitable allocation found.")'''
            return(candidates)
        except exceptions.MockException:
            return ([])
        except Exception as e:
            raise


    ## Restarts the job or a subchain of jobs on the remote machine.
    #  @param           self        The object pointer.
    #  @param [in,out]  jobRecord   (*BaseModel*) - The Job database record to be restarted.
    #  @throw Exception
    def _restart(self, jobRecord):
# ----------------------------------------------------------------------------------------------------------------------
        # Create a record / records in the RestartedJobs table
        try:
            self.logger.debug("[Job ID: %d] Job to be restarted." % jobRecord.id)

            # we need to know all predecessors because of the dependency string in the submission
            preds = dbv.JobView.select().where(dbv.JobView.job_id == jobRecord.id,
                                  dbv.JobView.predecessor_state != JobStatus.FAILED.name)

            predecessors = [db.Job.get(db.Job.id == p.predecessor_id).pbsId for p in preds]
            jobId        = self.remoteMachine.submitJob(jobRecord.fileName,
                                                        predecessors if predecessors != [] else None)

            new = jobRecord.copyAndCreate(jobId)
            if new is None:
                raise Exception("Error creating database record for restarted job of job %d." % jobRecord.id)
            db.RestartedJobs.create(old_job = jobRecord.id, new_job = new.id)

            # Job reference in the KWaveScaling record needs to be updated
            try:
                with db.psqlDB.atomic():
                    rec     = db.KWaveScaling.get(db.KWaveScaling.job == jobRecord)
                    rec.job = new
                    rec.save()
            except peewee.DoesNotExist:
                # For some tasks, performance data are not collected
                self.logger.info("KWaveScaling record does not exist for job ID %d." % jobRecord.id)

            # Set restarted job as failed
            with db.psqlDB.atomic():
                jobRecord.setStatus(JobStatus.FAILED)

            # Modify me in job dependencies records
            for p in preds:
                jd = db.JobDependency.get(db.JobDependency.predecessor == p.predecessor_id)
                with db.psqlDB.atomic():
                    jd.job = new.id
                    jd.save()

            # No transfers are needed because job scripts are still available on the remote machine
            # Are there dependant jobs on the jobRecord?
            dependencies = db.JobDependency.select().where(db.JobDependency.predecessor == jobRecord.id)
            if len(dependencies) > 0:
                self.logger.debug("[Job ID %d] Job has dependencies." % jobRecord.id)
                for d in dependencies:  # update the predecessor in dependencies
                    with db.psqlDB.atomic():
                        d.predecessor = new.id
                        d.save()
                    # Error jobs need to be restarted
                    dependantJob = db.Job.get(db.Job.id == d.job)
                    if dependantJob.isStatus(JobStatus.ERROR):
                        self._restart(dependantJob)

                    # Hold jobs need to be altered
                    elif dependantJob.isStatus(JobStatus.HOLD):
                        # qalter + modify job record
                        self.remoteMachine.restartJob(dependantJob.pbsId,
                                                      predecessors if predecessors != [] else None)
                        self.logger.debug("Job %d has been altered. Remote ID is %s"
                                      % (dependantJob.id, dependantJob.pbsId))
                        #dependantJob.pbsId = jobId
                        #dependantJob.save()
        except Exception as e:
            raise e

    ## Creates an instance of the used remote computational machine.
    #  In a case of error, KeyError is raised.
    #  @param self      The object pointer.
    #  @throw KeyError  Remote machine could not be set.
    def _setRemoteMachine(self):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            self.remoteMachine = RemoteMachine.factory(self._tpRecord.hpc.name,
                                                       self._tpRecord.planner.login,
                                                       self._tpRecord)
        except Exception:
            raise KeyError(sys.exc_info())
        
    ## Create and instantiate the specific dependency-task graph class.
    #  Specific class is instantiated.
    #  @param       self        The object pointer.
    #  @param [in]  candidates (*list*) - Tuples of (Allocation, HPC).
    #  @throw Exception
    def _createDependencyGraph(self, candidates):
# ----------------------------------------------------------------------------------------------------------------------
       try:
           classSuffix = "Workflow"
           prefix      = self._mediumParameters.workflowName
           args        = (self._mediumParameters.sonications) # Chain specific arguments
           targetClass = str(self._mediumParameters.workflowEnumObject) + classSuffix
           
           self._dependencyGraph = DependencyGraph.factory(targetClass)    # throws ValueError
           self._dependencyGraph(prefix, candidates, self._tpRecord, self._mediumParameters, args) # throws ValueError
       except Exception:
           raise # propagate exceptions

    ## Returns the actual time stamp in a form "Y-m-d_H-M-S".
    #  This is used for naming folders and files.
    #  @param   self    The object pointer.
    #  @rtype   string
    #  @return  Time stamp as a string in a form "Y-m-d_H-M-S".
    def _getActTimestampString(self): 
# ----------------------------------------------------------------------------------------------------------------------
        return '{:%Y-%m-%d_%H-%M-%S}'.format(datetime.datetime.now())
    
## Main function
#  Just for testing.            
def main():
    # testing
    try:
        pass

    except Exception as e:
        print(str(e))
    finally:    
        pass

def testDepGraph():
    try:
        path = os.path.join(os.getcwd(), 'testfiles')
        fileName = "PLAN-EXAMPLE-AUTO-DATA.h5"
        fileName = "PLAN-EXAMPLE-REAL-DATA.h5"

        #fileName = 'input_data_0128_0128_0128_lin_ll_hom_p0_linear.h5'
        #fileName = 'mockTreatmentPlanCT.h5'
        #fileName = "plan_96_192_128-S1.h5"
        #fileName = 'mock-treatment-plan.h5'
        allocation = 2
        hpc = 2 #
        fileName = 'PLAN-ARTIFICIAL-DATA-SINGLE-ELEMENT.h5'
        fileName = 'output_planning_file.h5'

        tp = db.TreatmentPlan.create(planner=1,
                                     status=db.TreatmentPlanState.get(db.TreatmentPlanState.name == TPStatus.NEW.name),
                                     base_folder_path=path,
                                     plan_file_name=fileName,
                                     #hpc=hpc,
                                     #allocation=allocation
                                     )
        test = DispatchAndTransfer(tp)
        test.process()
    except Exception as e:
        print(str(e))
        excType, excObj, tb = sys.exc_info()
        print("Unexpected error:", excObj)
        print("Line No: ", tb.tb_lineno)
    finally:
        pass
        #test._dependencyGraph.print()

if __name__ == '__main__':
    #main()

    testDepGraph()
