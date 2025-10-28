#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ======================================================================================================================
##
# @file         allocation.py
#
# @author	    Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
# 	            martajaros@fit.vutbr.cz
#
# @brief        The Allocation model definition. 
#              
# @version      1.3
#
# @date         19 December 2018 (created) \n
#               27 June     2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

from .allocation_state import AllocationState
from .currency import Currency
from database.database import BaseModel
from common import AllocationStates

from peewee import AutoField, TextField, DateTimeField, ForeignKeyField, FloatField, IntegerField
import datetime


## The Allocation class.
#
#  Defines the Allocation Peewee model. Defines k-Plan allocations
#  @param [in] BaseModel (*peewee model*) - Inheritance.           
class Allocation(BaseModel):
# ---------------------------------------------------------------------------------------------------------------------- 
    ## Allocation identifier.
    id          = AutoField()
    ## Allocation name (unique). Serves as a project name.
    name        = TextField(unique=True)
    ## Timestamp when the allocation starts.      
    start_date  = DateTimeField(default=datetime.datetime.now)
    ## Expiry date (timestamp) of the allocation.
    expiry_date = DateTimeField(null=False)
    ## Allocation state ID. Foreign key to the AllocationState model.
    state       = ForeignKeyField(AllocationState, null=False)
    ## Priority
    priority    = IntegerField(default=0)
    ## Price
    price       = FloatField(default=0.0)
    ## Currency
    currency    = ForeignKeyField(Currency, null=False)


    ## Public function update compares the expiry date of the allocation with actual time stamp.
    #  If the allocation is expired, its status is changed to *EXPIRED* and saved.
    #  @param   self        The object pointer.
    #  @throw   Exception   BaseModel could not be updated.
    def updateState(self):
        try:
            if self.expiry_date < datetime.datetime.now():
                expiredState = AllocationState.get(AllocationState.label == AllocationStates.EXPIRED.name)
                self.state   = expiredState    
                self.save()
        except Exception:    
            raise

    ## Overridden peewee save method.
    #  @param       self        The object pointer.
    #  @param [in]  args        Args of the peewee save() method. 
    #  @param [in]  kwargs      Kwargs of the peewee save() method.   
    #  @rtype       int
    #  @return      Number of rows modified.
    #  @throw       Exception   BaseModel could not be saved.
    def save(self, *args, **kwargs):
        try:
            if self.expiry_date < datetime.datetime.now():
                expiredState = AllocationState.get(AllocationState.label == AllocationStates.EXPIRED.name)
                self.state   = expiredState  
            return(super(Allocation, self).save(*args, **kwargs))
        except Exception:
            raise  
            
    ## Public method to obtain the allocation status.
    #  @param   self   The object pointer.  
    #  @rtype   tuple
    #  @return  Tuple of the AllocationState ID and name.   
    @property       
    def status(self):        
        return(self.state, self.state.label)
            
    ## Public method to change the status.
    #  @param       self        The object pointer.  
    #  @param [in]  newStatus   (*BaseModel*) - AllocationStates object.     
    #  @throw       Exception   BaseModel could not be updated.
    @status.setter
    def status(self, newStatus):        
        try:
            self.state = AllocationState.get(AllocationState.label == newStatus.name)
            self.save()
        except Exception:
            raise            
     
    ## Getter of the allocation name.
    #  @param  self     The object pointer.  
    #  @rtype  string 
    #  @return Allocation name as a human-readable string.
    def getName(self):
        return(self.name)


            
