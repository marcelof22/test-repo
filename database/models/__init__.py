#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ======================================================================================================================
##
# @file         /database/models/__init__.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        Initialization file for the database models.
#              
# @version      1.3
#
# @date         19 December 2018 (created) \n
#               06 March    2025 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

## @package database.models
#  Defines database models.
#
#  Each database model and its methods are implemented using the PeeWee framework. Foreign keys are implemented
#  using deferred relations.

from .hpc_state import HpcState
from .hpc import Hpc
#from .user_group_state import UserGroupState
#from .group import Group

from .hpc_queue import HpcQueue
#from .implementation_details import ImplementationDetails
#from .run import Run
#from .code_type import CodeType

#from .allowed_code import AllowedCode
#from .user import User
from .allocation_state import AllocationState
from .allocation import Allocation

#from .currency import Currency
#from .purchase_state import PurchaseState
#from .purchase import Purchase
#from .hpc_queue_allocation import HpcQueueAllocation
#from .purchase_resource import PurchaseResource

from .treatment_plan_state import TreatmentPlanState
from .treatment_plan import TreatmentPlan
from .job_state import JobState
from .job import Job

from .restarted_jobs import RestartedJobs
from .job_dependency import JobDependency
#from .file_type import FileType
#from .file import File

#from .license_state import LicenseState
#from .license_type import LicenseType
#from .license import License

#from .kwave_scaling import KWaveScaling
#from .hpc_purchase import HpcPurchase

#from .alert import Alert
#from .alert_user import AlertUser

#from .change_log_entry import ChangeLogEntry

## @__all__ List of all objects as strings.
__all__ = ['HpcState',
           'Hpc',
           'UserGroupState',
           'Group',
           'HpcQueue',
           'ImplementationDetails',
           'Run',
           'CodeType',
           'AllowedCode',
           'User',
           'AllocationState',
           'Allocation',
           'Currency',
           'PurchaseState',
           'Purchase',
           'HpcQueueAllocation',
           'PurchaseResource',
           'TreatmentPlanState',
           'TreatmentPlan',
           'JobState',
           'Job',
           'RestartedJobs',
           'JobDependency',
           'FileType',
           'File',
           'LicenseState',
           'LicenseType',
           'License',
           'KWaveScaling',
           'HpcPurchase',
           'Alert',
           'AlertUser',
           'ChangeLogEntry']

## Gets all objects from the database.models module.
#  @return List of all objects.
#  @rtype  *list*
def getAllObjects():
    import importlib

    module = importlib.import_module('database.models')
    objects = []
    for name in __all__:
        obj = getattr(module, name, None)
        if obj:
            objects.append(obj)
    return objects
