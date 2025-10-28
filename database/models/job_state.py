#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         job_state.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Job Status model definition. 
#              
# @version      1.3
#
# @date         17 January  2019 (created) \n
#               26 June     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from database.database import BaseModel
from peewee import AutoField, TextField

## The JobState class.
#
#  Defines the JobState Peewee model. 
#  Defines all possible states in which a job may be.
#  @param [in] BaseModel (*peewee model*) - Inheritance.   
class JobState(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Identifier. 
    id   = AutoField()
    ## Job state's name (unique).
    name = TextField(unique=True)


    class Meta:
        exclude_from_logging = True
