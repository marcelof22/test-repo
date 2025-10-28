#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         restarted_jobs.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Restarted Jobs model definition. 
#              
# @version      1.3
#
# @date         19 December 2018 (created) \n
#               26 June     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel
from .job import Job
from peewee import ForeignKeyField, CompositeKey

## The RestartedJobs class.
#
#  Defines a relationship between two Job Peewee model. This model has composite key as its private key.
#  @param [in] BaseModel (*peewee model*) - Inheritance.   
class RestartedJobs(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Foreign key to the Job model. It is the old (restarted) job.
    old_job = ForeignKeyField(Job, backref='old_job')
    ## Foreign key to the Job model. It is the new job.
    new_job = ForeignKeyField(Job, backref='new_job')
    
    ## Meta class of the RestartedJobs model. 
    #  Defines a composite key.    
    class Meta:
        ## Composite key stands for the primary key of this class.
        primary_key = CompositeKey('old_job', 'new_job')
        exclude_from_logging = True
