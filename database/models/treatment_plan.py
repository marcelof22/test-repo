#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         treatment_plan.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Treatment Plan model definition. 
#              
# @version      1.3
#
# @date         19 December  2018 (created) \n
#               26 June      2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel, psqlDB
from .user import User
from .treatment_plan_state import TreatmentPlanState
from .hpc import Hpc
from .allocation import Allocation
from .purchase import Purchase
from common import JobStatus

from peewee import AutoField, ForeignKeyField, DateTimeField, FloatField, TextField, IntegerField, BooleanField
import datetime

## The TreatmentPlan class.
#
#  Defines the TreatmentPlan Peewee model. 
#  Abbreviation for treatment plan is TP.
#  @param [in] BaseModel (*peewee model*) - Inheritance.              
class TreatmentPlan(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------    
    ## Database identifier
    id                 = AutoField()
    ## Foreign key to the User model. Defines the planner of the TP.
    planner            = ForeignKeyField(User, null = False, backref='planner')
    ## Foreign key to the User model. Defines the reviewer of the TP.
    reviewer           = ForeignKeyField(User, null = True, backref='reviewer')
    ## Foreign key to the Allocation model.
    allocation         = ForeignKeyField(Allocation, null=True)
    ## Foreign key to the Purchase model.
    purchase           = ForeignKeyField(Purchase, null=True)
    ## Foreign key to the HPC model.
    hpc                = ForeignKeyField(Hpc, null=True)
    ## Foreign key to the TreatmentPlanState model.
    status             = ForeignKeyField(TreatmentPlanState)
    ## Timestamp when the TP was created.
    date               = DateTimeField(default=datetime.datetime.now)
    ## Calculation progress.
    progress           = FloatField(default=0.0)
    ## Path to the base folder on the k-Dispatch machine. 
    #  Base folder is a location where TP and result file are stored.
    base_folder_path   = TextField()
    ## Name of the treatment plan file.
    plan_file_name     = TextField()
    ## Name of the result file.
    result_file_name   = TextField(null=True)
    ## Timestamp when the TP's status was updated recently.
    status_time_stamp  = DateTimeField(default=datetime.datetime.now)
    ## Number how many times the TP has been restarted.
    restarts_number    = IntegerField(default=0)
    ## Maximum number of available restarts.
    max_restarts       = IntegerField(default=5)
    ## Type name
    type_name          = TextField(null=True)
    ## Note or error message.
    error_note         = TextField(null=True)
    ## Remote space has been cleaned
    remote_cleaned     = BooleanField(default=False)
    ## Consumed units (actual value, not recalculated by factor).
    #  Actual price is multiplied by two factors: Purchase.factor, HpcQueueAllocation.cost_per_unit.
    consumed           = FloatField(default=0.0)

    class Meta:
        exclude_from_logging = True

    ## Get Sorted Fields static method.
    #  @rtype   list
    #  @return  Sorted model fields in order as they are defined.
    @staticmethod
    def getSortedFields():
        return(TreatmentPlan._meta.sorted_field_names)
        
    ## Get Sorted Fields Filtered static method.
    #  @rtype   list
    #  @return  Sorted model fields in order as they are defined without the ID.     
    @staticmethod    
    def getSortedFieldsFiltered():
        forbiddenFields = [TreatmentPlan.id.name] 
        fieldNames = [field for field in TreatmentPlan.getSortedFields() if field not in forbiddenFields]
        return(fieldNames)
    
    ## Getter of the treatment plan's (TP) ID.
    #  @param   self The object pointer
    #  @rtype   int
    #  @return  TP's ID.
    @property
    def getId(self):
        return(self.id)
    
    ## Getter of the pointer to the Allocation table.
    #  @param   self The object pointer
    #  @rtype   BaseModel
    #  @return  Pointer to the Allocation model.
    @property
    def getAllocation(self):
        return(self.allocation)
    
    ## Getter of the base folder path.
    #  @param   self The object pointer
    #  @rtype   string
    #  @return  Base folder path.
    @property
    def baseFolderPath(self):
        return(self.base_folder_path)
    
    ## Setter of the base folder path
    #  @param       self            The object pointer.
    #  @param [in]  baseFolderPath  (*string*) - New base folder path.
    @baseFolderPath.setter
    def baseFolderPath(self, baseFolderPath):
        self.base_folder_path = baseFolderPath
        self.save()
    
    ## Getter of the planning file name.
    #  @param   self The object pointer
    #  @rtype   string
    #  @return  Planning file name.
    @property
    def planFileName(self):
        return(self.plan_file_name)
        
    ## Getter of the result file name.
    #  @param   self The object pointer
    #  @rtype   string
    #  @return  Result file name.
    @property
    def resultFileName(self):
        return(self.result_file_name)    
        
    ## Setter of the result file name.
    #  @param       self    The object pointer
    #  @param [in]  name    (*string*) - Result file name.
    @resultFileName.setter
    def resultFileName(self, name):
        self.result_file_name = name
        self.save()

    ## Getter of the type name (identifies the workflow name).
    #  @param   self The object pointer
    #  @rtype   string
    #  @return  Type name.
    @property
    def typeName(self):
        return (self.type_name)

    ## Setter of the type name (identifies the workflow name).
    #  @param       self    The object pointer
    #  @param [in]  name    (*string*) - Type name.
    @typeName.setter
    def typeName(self, name):
        self.type_name = name
        self.save()


    ## Setter of Planning file name.
    #  @param       self    The object pointer.
    #  @param [in]  name    (*string*) - Planning file name.
    @planFileName.setter
    def planFileName(self, name):
        self.plan_file_name = name
        self.save()
    
    ## Public function that changes treatment plan's status and updates status time stamp.
    #  @param       self        The object pointer.
    #  @param [in]  newStatus   (*JobStatus enumeration class*) - Name of the new status.
    def setStatus(self, newStatus):
        self.status = TreatmentPlanState.get(TreatmentPlanState.name == newStatus.name)
        self.status_time_stamp = datetime.datetime.now()
        self.save() 
    
    ## Public getter of the TP's status.
    #  @param   self The object pointer.
    #  @rtype   tuple
    #  @return  Tuple of the status ID (*BaseModel*) and its name (*string*).
    def getStatus(self):
        return(self.status, self.status.name)
    
    ## Getter of the number of restarts
    #  @param   self The object pointer.
    #  @rtype   int
    #  @return  Number of restarts.
    @property
    def restartsNumber(self):
        return(self.restarts_number)

    ## Getter of the error note.
    #  @param   self    The object pointer.
    #  @rtype   string
    #  @return  Error note.
    @property
    def errorNote(self):
        return(self.error_note)

    ## Setter of the error note.
    #  @param       self    The object pointer.
    #  @param  [in] note    (*string*) - Error note.
    @errorNote.setter
    def errorNote(self, note):
        self.error_note = note
        self.save()
        
    ## Setter method that increase the number of restarts by 1. 
    #  @param   self    The object pointer.
    def incRestartsNumber(self):
        self.restarts_number = self.restarts_number + 1
        self.save()
    
    ## Getter of the maximum number fo restarts.
    #  @param   self    The object pointer.
    #  @rtype   int
    #  @return  Maximum number of available restarts.
    @property
    def maxRestarts(self):
        return(self.max_restarts)

    ## Getter of the indicator whether the remote space has been cleaned after the computation.
    #  @param   self    The object pointer.
    #  @rtype   bool
    #  @return  True if the remote space has been cleaned.
    @property
    def remoteCleaned(self):
        return(self.remote_cleaned)

    ## Setter of the indicator of the clean remote space.
    #  @param       self        The object pointer.
    #  @param  [in] isCleaned   (*bool*) - True if the space has been cleaned.
    @remoteCleaned.setter
    def remoteCleaned(self, isCleaned):
        self.remote_cleaned = isCleaned
        self.save()

    ## Update Progress function.
    #  Uses `calculate_db_progress` database stored procedure.
    #  Calculates progress using all TP's jobs (that are not failed, error, deleted).
    #  Changes TP's progress value in the database.  
    #  @param   self      The object pointer.
    #  @throw   Exception Error in database transaction when performing the procedure.
    def updateProgress(self):
        try:
            with psqlDB.transaction():
                # Calculate the actual progress over all jobs
                cur = psqlDB.cursor()
                cur.callproc('calculate_tp_progress', (self.id,))
                res = cur.fetchall()[0][0]    # Tuple in list is returned	
                if res is None:
                    res = 0.0
                self.progress = res
                self.save()
        except Exception:
            raise
            
    ## Public function thats counts used core hours by all treatment plan's jobs. 
    #  @param   self        The object pointer.
    #  @rtype   float
    #  @return  Number of used core hours.
    #  @throw   Exception   Error in database transaction when performing the procedure.
    def countUsedCoreHours(self):
        try:
            with psqlDB.transaction():
                # Summarizes the total number of used core hours over all jobs
                cur = psqlDB.cursor()
                cur.callproc('calculate_tp_used_core_hours', (self.id,))
                res = cur.fetchall()[0][0]    # Tuple in list is returned	
                return(res)
        except Exception:
            raise
            
    ## Public function to count billed core hours of all treatment plan's jobs. 
    #  Billed core hours are used core hours multiplied by hpc queue cost factor.
    #  @param   self        The object pointer.
    #  @rtype   float
    #  @return  Number of billed core hours. 
    #  @throw   Exception   Error in database transaction when performing the procedure.
    def countBilledCoreHours(self):
        try:
            self.updateJobsBilledCoreHours() # actualization
            with psqlDB.transaction():
                # Summarizes the total number of used core hours over all jobs
                cur = psqlDB.cursor()
                cur.callproc('calculate_tp_billed_core_hours', (self.id,))
                res = cur.fetchall()[0][0]    # Tuple in list is returned	
                return(res)
        except Exception:
            raise            

    ## Public function that goes through all TP's jobs, calculates billed core hours and store it into the Jobs' 
    #  records.
    #  @param self      The object pointer.
    #  @throw Exception Error in performing the database transaction.
    def updateJobsBilledCoreHours(self):
        from database.models import Job
        try:
            with psqlDB.transaction():
                jobs = Job.select().where(Job.treatment_plan == self.id)
                if jobs is not None:
                    for j in jobs:
                        # calculate billed core hours for each job
                        j.countBilledCoreHours()
        except Exception:
            raise
 
    ## Sum reserved core hours from all TP's active (not failed, in error or deleted) jobs.
    #  @param   self    The object pointer.           
    #  @rtype   float 
    #  @return  Sum of reserved core hours over all jobs in the treatment plan.
    #  @throw   peewee.DoesNotExist Error in the model retrieval.
    #  @throw   Exception 
    def getReservedCoreHours(self):
        from database.models import Job
        result = 0.0
        try:
            jobs = Job.select().where(Job.treatment_plan == self.id,
                                      Job.status.name != JobStatus.ERROR.name,
                                      Job.status.name != JobStatus.FAILED.name,
                                      Job.status.name != JobStatus.DELETED.name)
            if jobs is not None:
                for j in jobs:
                    result += j.coreHoursReserved
        except Exception:
            raise
        finally:
            return(result)
