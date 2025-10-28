#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         job_dependency.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Job Dependency model definition. 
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
from peewee import AutoField, ForeignKeyField

## The JobDependency class.
#
#  Defines a relationship (dependency) between two Job Peewee models where the 'job' is dependant on the 'predecessor'.     
#  This enables to store complex workflows.
#  @param [in] BaseModel (*peewee model*) - Inheritance.   
class JobDependency(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Identifier.
    id          = AutoField()
    ## Remote job ID. Foreign key to the Job model.
    job         = ForeignKeyField(Job, backref='job')
    ## Preceding job ID. Foreign key to the Job model.
    predecessor = ForeignKeyField(Job, backref='predecessor')


    class Meta:
        exclude_from_logging = True

