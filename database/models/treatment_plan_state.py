#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         treatment_plan_state.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Treatment Plan State model definition. 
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

## The TreatmentPlanState class.
#
#  Defines the TreatmentPlanState Peewee model - used for treatment plans. 
#  Defines all possible states of treatment plan.
#  @param [in] BaseModel (*peewee model*) - Inheritance.
class TreatmentPlanState(BaseModel):
# ----------------------------------------------------------------------------------------------------------------------            
    ## Database identifier.
    id   = AutoField()
    ## Name of the treatment plan state.
    name = TextField(unique=True)


    class Meta:
        exclude_from_logging = True
