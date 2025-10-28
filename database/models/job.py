#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         /database/models/job.py
#
# @author       Marta Jaros \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Job model definition. 
#              
# @version      1.3
#
# @date         19 December  2018 (created) \n
#               03 March     2025 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel, psqlDB
from .job_state import JobState
from .run import Run
from .treatment_plan import TreatmentPlan
from .purchase_resource import PurchaseResource
from common import JobStatus

from peewee import AutoField, DateTimeField, FloatField, ForeignKeyField, IntegerField, TextField
from peewee import DoesNotExist
import datetime


## The Job class.
#
#  Defines the Job Peewee model. 
#  Job is a remote instance of task (in a workflow) submitted using a submission script.
#  @param [in] BaseModel (*peewee model*) - Inheritance.        
class Job(BaseModel):
# ---------------------------------------------------------------------------------------------------------------------- 
    ## Remote job identifier.
    id                     = AutoField()
    ## Job is created within this treatment plan. Foreign key to the TreatmentPlan model. 
    treatment_plan         = ForeignKeyField(TreatmentPlan)
    ## Run configuration. Foreign key to the Run model.
    purchase_resource      = ForeignKeyField(PurchaseResource, null=True)
    ## Run configuration. Foreign key to the Run model.
    run                    = ForeignKeyField(Run, null=True)
    ## Job's state. Foreign key to the JobState model.
    status                 = ForeignKeyField(JobState)
    ## Remote job identifier from the batch system.
    pbs_id                 = TextField(null=True)
    ## Submission script's file name.
    file_name              = TextField(null=True) 
    ## Time stamp when the job's state has been changed for the last time.
    last_change_time_stamp = DateTimeField(default=datetime.datetime.now) # when the status was changed
    ## Time stamp when the last records update has been performed by the monitor module.
    update_time_stamp      = DateTimeField(default=datetime.datetime.now) # when the last update happened
    ## Threshold for last change time stamps. It this threshold is exceeded, the remote job is considered as suspicious. 
    time_stamp_threshold   = IntegerField(default=300) # minutes
    ## Number of reserved core hours for the job's calculation.
    core_hours_reserved    = FloatField(default=0.0)
    ## Number of core hours actually used by the job.
    core_hours_used        = FloatField(default=0.0)
    ## Number of billed core hours.
    core_hours_billed      = FloatField(default=0.0)
    ## Expected disk space to be consumed by job's output files.
    expected_file_size     = FloatField(null=True)
    ## Job's error message, received from the remote batch system.
    error_msg              = TextField(default='ok')
    ## Job's phase.
    job_phase              = TextField()
    ## Job's progress.
    progress               = FloatField(default=0.0)
    ## Number of nodes used on the remote machine.
    nodes_number           = IntegerField(null=True)
    ## Maximum wall clock time in minutes.
    wall_clock             = IntegerField(null=True)

    class Meta:
        exclude_from_logging = True

    ## Public function isStatus compares Job's status with the compared one and returns boolean values.
    #  @param       self            The object pointer.
    #  @param [in]  comparedStatus  (*JobStatus enumeration class*) - Compared status.
    #  @rtype bool
    #  @return *True* is both statuses are same, otherwise *False*.
    #  @throw Exception If states could not be compared.
    def isStatus(self, comparedStatus):
        try:
            return(self.status == JobState.get(JobState.name == comparedStatus.name))
        except Exception:
            raise
    
    ## Getter of the PBS ID (ID obtained from the remote submission system).
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Job submission ID.
    @property
    def pbsId(self):
        return(self.pbs_id)
    
    ## Setter of the PBS ID (ID obtained from the remote submission system).
    #  @param       self The object pointer.
    #  @param [in]  id   (*string*) - Job submission ID.
    @pbsId.setter    
    def pbsId(self, id):    
        self.pbs_id = id
        self.save()
    
    ## Getter of the error mesage (obtained from the remote submission system).
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Error message.
    @property
    def errorMsg(self):
        return(self.error_msg)
     
    ## Getter of the job's last change time stamp. It is a time when the job's status was changed for the last time.
    #  @param   self The object pointer.
    #  @rtype   datetime.datetime class 
    #  @return  Time stamp.
    @property
    def lastChangeTimeStamp(self):
        return(self.last_change_time_stamp)
    
    ## Getter of the job's status
    #  @param   self The object pointer.
    #  @rtype   BaseModel
    #  @return  Status object instance from which its name and ID can be obtained.
    def getStatus(self):
        return(self.status)
        
    ## Setter of the job's status. `last_change_time_stamp` is also updated.
    #  @param       self        The object pointer.  
    #  @param [in]  newStatus   (*JobStatus enumeration class*) - New status.
    def setStatus(self, newStatus):
        self.status = JobState.get(JobState.name == newStatus.name)
        self.last_change_time_stamp = datetime.datetime.now()
        self.save()
    
    ## Setter of the error message (obtained from the remote submission system).
    #  @param       self The object pointer.
    #  @param [in]  msg  (*string*) - Error message.    
    @errorMsg.setter
    def errorMsg(self, msg):
        self.error_msg = msg
        self.save()
      
    ## Getter of the used (consumed) core hours.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Consumed core hours.
    @property
    def coreHoursUsed(self):    
        return(self.core_hours_used)
        
    ## Getter of the billed core hours.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Billed core hours.
    @property
    def coreHoursBilled(self):    
        return(self.core_hours_billed)        
        
    ## Getter of the reserved core hours.
    #  @param   self The object pointer.
    #  @rtype   float
    #  @return  Reserved core hours.
    @property
    def coreHoursReserved(self):    
        return(self.core_hours_reserved)    

    ## Setter of the reserved core hours.
    #  @param       self    The object pointer.
    #  @param [in]  hours   (*float*) - Reserved core hours.
    @coreHoursReserved.setter
    def coreHoursReserved(self, hours):    
        self.core_hours_reserved = hours
        self.save()         
        
    ## Assigns used (consumed) core hours.
    #  Expected assignment: `core_hours_used = walltime in hours(retrieved from cluster) * hpcqueue.cost_factor`
    #  @param       self    The object pointer.
    #  @param [in]  hours   (*float*) - Number of core hours consumed.
    @coreHoursUsed.setter
    def coreHoursUsed(self, hours):
        self.core_hours_used = hours
        self.save()
    
    ## Getter of the file name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  File name.
    @property
    def fileName(self):    
        return(self.file_name)
        
    ## Setter of the file name.
    #  @param       self The object pointer.
    #  @param [in]  name (*string*) - File name.
    @fileName.setter
    def fileName(self, name):    
        self.file_name = name 
        self.save()

    ## Getter of the nodes_number.
    #  @param  self The object pointer.
    #  @rtype  int
    #  @return Number of used cluster nodes.
    @property
    def nodes(self):
        return (self.nodes_number)

    ## Setter of the nodes_number.
    #  @param       self        The object pointer.
    #  @param [in]  nodesNumber (*int*) - Number of cluster nodes used for the computation.
    @nodes.setter
    def nodes(self, nodesNumber):
        self.nodes_number = nodesNumber
        self.save()

    ## Getter of the wall_clock.
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Wall clock in minutes.
    @property
    def wallClock(self):
        return (self.wall_clock)

    ## Setter of the wall_clock.
    #  @param       self        The object pointer.
    #  @param [in]  wallClock   (*int*) - Number minutes for the task run.
    @wallClock.setter
    def wallClock(self, wallClock):
        self.wall_clock = wallClock
        self.save()

    ## Public function that counts billed core hours.
    #  Used core hours are converted onto the billed core hours
    #  using the billing factor of the concrete HPC and used queues.
    #  @param self The object pointer.
    #  @throw peewee.DoesNotExist   The BaseModel could not be retrieved.
    #  @throw peewee.IntegrityError The BaseModel could not be updated. 
    def countBilledCoreHours(self):
        try:
            with psqlDB.atomic():
                hpcQueue = Run.get(Run.id == self.run).queue
            
                self.core_hours_billed = self.core_hours_used * hpcQueue.costFactor
                self.save(only=self.dirty_fields)
        except Exception:
            raise
            
    ## Public method that estimates required core hours.
    #  Updates core_hours_reserved field. 
    #  Estimation calculation: `number of used nodes * HPC queue's factor * job's maximum wall-clock time`.
    #  @param self The object pointer.
    def estimateCoreHours(self):
        try:
            factor = self.run.queue.costFactor
            self.coreHoursReserved = self.nodes * self.wallClock * factor
        except Exception:
            raise
    
    ## Public method that resets job's core hours reserved.
    #  @param self The object pointer.
    #  @throw peewee.IntegrityError The BaseModel could not be updated. 
    def resetCoreHoursReserved(self):
        try:
            self.core_hours_reserved = 0.0
            self.save()
        except Exception:    
           raise
           
    ## Overridden peewee save method.
    #  Update time stamp is updated while saving.
    #  @param           self    The object pointer.
    #  @param   [in]    args    Args of the peewee save() method.
    #  @param   [in]    kwargs  Kwargs of the peewee save() method.  
    #  @rtype   int
    #  @return  Number of rows modified.
    #  @throw   Exception The BaseModel could not be saved.
    def save(self, *args, **kwargs):
        try:
            self.update_time_stamp = datetime.datetime.now()
            return(super(Job, self).save(*args, **kwargs))
        except Exception:
            raise

    ## Public property method that returns used HPC Queue (FK).
    #  @param self The object pointer.
    #  @throw Reraises exception.
    @property
    def hpcQueue(self):
        try:
            hpcQueue = self.run.queue
            return(hpcQueue)
        except:
            raise

    ## Copies useful details from a crashed job to the new job.
    #  New Job database instance is created.
    #  @param         self          The object pointer.
    #  @param   [in]  newJobPBSId   (*string*) - PBS ID of the new (restarted) job.
    #  @rtype   None | peewee.BaseModel
    #  @return  Database Job object or None if the job was not created.
    #  @throw   Exception
    def copyAndCreate(self, newJobPBSId):
        try:
            queuedStatusId = JobState.get(JobState.name == JobStatus.QUEUED.name)
            jobRec = None

            # Get or create a job record
            try:
                jobRec = Job.get(Job.pbs_id == newJobPBSId, Job.treatment_plan == self.treatment_plan)
            except DoesNotExist:
                with psqlDB.atomic():
                    jobRec = Job.create(status         = queuedStatusId,
                                        treatment_plan = self.treatment_plan,
                                        pbs_id         = newJobPBSId,
                                        job_phase      = self.job_phase,
                                        file_name      = self.fileName,
                                        run            = self.run)
            else:  # Update the record
                jobRec.status    = queuedStatusId
                jobRec.job_phase = self.job_phase
                jobRec.file_name = self.fileName
                jobRec.run       = self.run
                jobRec.save()
            finally:
                return(jobRec)
        except Exception:
            raise
