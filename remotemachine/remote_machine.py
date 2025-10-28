# ======================================================================================================================
##
# @file         remotemachine/remote_machine.py
#
# @author       Marta Jaros   \n
#               Faculty of Information Technology \n
#               Brno University of Technology \n
#               martajaros@fit.vutbr.cz
#
# @brief        The Remote Machine abstract class.
#
# @version      1.3
#
# @date         22 June    2021 (created) \n
#               21 January 2024 (revised)
#
# @copyright    Copyright (C) 2019 SC\@FIT Research Group, Brno University of Technology, CZ.
#
# ======================================================================================================================

# ----------------------------------------------------------------------------------------------------------------------
# ======================================== The Remote Machine Abstract Class ===========================================
# ----------------------------------------------------------------------------------------------------------------------

from   abc    import ABC, abstractmethod
from   common import ExecDetails
from   string import Template
from   enum   import Enum
import logging
import fabric
import fabric.exceptions
import posixpath

import os
import pwd

## The Remote Machine abstract class.
#  It creates and updates records in the performance database according to the specific workflow type.
class RemoteMachine(ABC):

    ## @var _tpRecord
    #  Treatment Plan record.
    _tpRecord                  = None

    # Variables filled with default values:
    ## @var _name
    #  Human readable name of the machine (used also in database).
    _name                      = ""
    ## @var _adminName
    #  Administrator of the machine. The name used when logging in.
    _adminName                 = ""
    ## @var _dispatcherUser
    #  User name used in paths on the k-Dispatch machine.
    _dispatcherUser            = ""
    ## @var _userName
    #  Name of the treatment plan submitter.
    _userName                  = ""
    ## @var _homePathTemplate
    #  Treatment plan's home path on the k-Dispatch disk.
    _homePathTemplate          = "/home/$adminName/tp_%d"
    ## @var _workPathTemplate
    #  Work path on the k-Dispatch disk.
    _workPathTemplate          = "/home/$adminName/dispatcher"
    ## @var _programsPath
    #  Path to the folder with executable on the remote site.
    _programsPath              = ""
    ## @var _sshKeyFilePath
    #  Path to the SSH key stored locally.
    _sshKeyFilePath            = ""
    ## @var _remote
    #  Remote machine URL.
    _remote                    = ""
    ## @var _remoteUserPathTemplate
    #  Path to the working directory (user's place) on the remote site.
    _remoteUserPathTemplate    = ""
    ## @var _remoteScratchPathTemplate
    #  Remote scratch folder template - project name, username and the treatment plan ID need to be added.
    _remoteScratchPathTemplate = ""
    ## @var _tempPathTemplate
    #  Temporary location on k-Dispatch.
    _tempPathTemplate          = "$homePath/tmp"
    ## @var _jobSubmit
    #  Command to submit a job.
    _jobSubmit                 = ""
    ## @var _jobSubmitDependency
    #  Command to submit a job that is dependent on different job.
    _jobSubmitDependency       = ""
    ## @var _jobAlter
    #  Alters job submission settings.
    _jobAlter                  =  ""
    ## @var _jobStat
    #  Requests job's status.
    _jobStat                   = ""
    ## @var _jobDeletion
    #  Deletes or cancels a job or jobs.
    _jobDeletion               = ""
    ## @var _modulesLoadCmd
    #  Command to load modules with tools and libraries on remote.
    _modulesLoadCmd            = ""
    ## @var _jobSubmissionDetails
    #  Job submission parameters, i.e., queue name, number of nodes/cores/MPI processes, OpenMP settings,
    #  wall-clock time, and output file.
    _jobSubmissionDetails      = {str(ExecDetails.QUEUE):    "",
                                  str(ExecDetails.NODES):    "",
                                  str(ExecDetails.CPUS):     "",
                                  str(ExecDetails.GPUS):     "",
                                  str(ExecDetails.WALLTIME): "",
                                  str(ExecDetails.MPI):      "",
                                  str(ExecDetails.OMP):      "",
                                  str(ExecDetails.OUTPUT):   ""}
    ## @var _jobScriptHeader
    #  Job script header template, uses Jinja tags.
    _jobScriptHeader           = ""

    ## @var _maxSubmittedJobs
    #  Maximum number of jobs that can be queued per user (admin)
    _maxSubmittedJobs          = None

    ## @var connection
    #  Fabric connection object.
    connection = None

    ## Fabric environment
    _connectionParams = {
        'abort_exception': fabric.exceptions.GroupException,
        'localroot': os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'no_ssh': False,
        'no_hg': False,
        'local_results': None,
        'local_configs': None,
        'verbose': False,
        'needs_tarballs': False,
        'pather': posixpath,
        'remote': None,
        'node_type': None,
        'dollar': "$",
        'machine_name': None,
        'disable_known_hosts': True,
        'warn_only': True,
        # The following variables are expected to be set in each module individually
        'host': '',
        'username': '',
        'key_filename': ''
    }

# ----------------------------------------------------------------------------------------------------------------------
# --------------------------------------------- Static and Other Methods -----------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------

    ## Getter of the local temporary location.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local temporary location path.
    @staticmethod
    def getDefaultLocalTempPath():
        if RemoteMachine._dispatcherUser == "":
            # @todo hard code it in docker - root user is used instead
            # 'icudova' is used in docker
            RemoteMachine._dispatcherUser = pwd.getpwuid(os.getuid())[0]

        return(Template(RemoteMachine._tempPathTemplate).substitute(
            homePath=Template(RemoteMachine._homePathTemplate).substitute(adminName=RemoteMachine._dispatcherUser)))

    ## Function connects to the computing machine to check whether it is online.
    #  @param   self The object pointer.
    def tryConnection(self):
        with self.connection.hide('running', 'stdout', 'stderr'):
            try:
                self.connection.run('ls')
            except Exception:
                raise RemoteMachine.RemoteMachineException(
                    RemoteMachine.Errors.MACHINEOFFLINE_ERR.value % self._remote)

# ----------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------- Getters and Setters --------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------

    ## Getter of remote machine's name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Remote machine's name (a part of the remote URL as well as the identifier in the database).
    @property
    def name(self):
        return (self._name)

    ## Getter of the admin's name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Admin's name.
    @property
    def adminName(self):
        return (self._adminName)

    ## Getter of the user's (submitter) name.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  User's (submitter) name.
    @property
    def userName(self):
        return (self._userName)

    ## Getter of the local home path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local home path.
    @property
    def localHomePath(self):
        return (Template(self._homePathTemplate).substitute(adminName=self.adminName))

    ## Getter of the local work path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local work path.
    @property
    def localWorkPath(self):
        return (Template(self._workPathTemplate).substitute(adminName=self.adminName))

    ## Getter of the remote user's work path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Remote work path.
    @property
    def remoteWorkPath(self):
        return (self._remoteUserPathTemplate)

    ## Getter of the remote scratch path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Remote scratch path.
    @property
    def remoteScratchPath(self):
        return (self._remoteScratchPathTemplate)

    ## Getter of the remote path where program binaries are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Binaries locations.
    @property
    def programsPath(self):
        return (self._programsPath)

    ## Getter of the local temporary location.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Local temporary location path.
    @property
    def localTempPath(self):
        return (Template(self._tempPathTemplate).substitute(homePath=self.localHomePath))

    ## Getter of the remote path where the results are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Path to the results stored remotely.
    @property
    def resultsPath(self):
        return (os.path.join(self.remoteScratchPath, "results"))

    ## Getter of the remote path where the submission job scripts are located.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Path to the results stored remotely.
    @property
    def jobScriptsPath(self):
        return (os.path.join(self.remoteWorkPath, "job_scripts"))

    ## Getter of the remote URL.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Binaries location.
    @property
    def remote(self):
        return (self._remote)

    ## Getter of the local SSH key file path.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  SSH key file path.
    @property
    def sshKeyFilePath(self):
        return (self._sshKeyFilePath)

    ## Getter of the command for remote job submission without job dependencies.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Job submission command.
    @property
    def jobSubmitCmd(self):
        return (self._jobSubmit)

    ## Getter of the command for job dependency definition.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Defines job dependency in a submission.
    @property
    def jobDependencyCmd(self):
        return (self._jobDependency)

    ## Getter of the command for altering the job (changing its submission settings).
    #  It does not include submission parameters, just a command.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Job alter command.
    @property
    def jobAlterCmd(self):
        return (self._jobAlter)

    ## Getter of the command for requiring the job status.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Job status command.
    @property
    def jobStatCmd(self):
        return (self._jobStat)

    ## Getter of the command for deleting the remote job (delete or cancel + delete).
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Job deletion command, includes its cancellation if required.
    @property
    def jobDeleteCmd(self):
        return (self._jobDeletion)

    ## Getter of job submission settings.
    #  @param   self The object pointer.
    #  @rtype   dict
    #  @return  Job submission settings.
    @property
    def jobSubmissionDetails(self):
        return (self._jobSubmissionDetails)

    ## Getter of the command for loading the remote modules with tools and libraries.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Module load command.
    @property
    def modulesLoadCmd(self):
        return (self._modulesLoadCmd)

    ## Getter of job script header (specific commands for used batch scheduler).
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Jobs script header including Jinja tags.
    @property
    def jobScriptHeader(self):
        return (self._jobScriptHeader)

    ## Getter of connection parameters.
    #  @param   self The object pointer.
    #  @rtype   dict
    #  @return  Dictionary with Fabric 2.x connection parameters.
    @property
    def connectionParams(self):
        return (self._connectionParams)

# ----------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------- Errors and Exceptions ----------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------


    ## The Errors enumeration class.
    #  This class defines error messages for error that may occur while parsing the file.
    #  @param [in]  Enum     Enum from the enum module.
    class Errors(Enum):
        MACHINEMISS_ERR    = 'Remote machine not found.'
        MACHINEOFFLINE_ERR = 'Remote machine (%s) not available.'
        SSHKEY_ERR         = 'Missing SSH keys.'
        SUBMISSION_ABORT   = 'Submission aborted.'


    ## @var _errMsg
    #  An error string. This string is stored in the database if the parser crashes.
    _errMsg = None

    ## Getter of the error message.
    #  @param   self The object pointer.
    #  @rtype   string
    #  @return  Error message.
    @property
    def errorMessage(self):
        return(self._errMsg)

    ## Setter of the error message.
    #  @param       self             The object pointer.
    #  @param [in]  msg  (*string*) - Error message.
    @errorMessage.setter
    def errorMessage(self, msg):
        self._errMsg = msg

    ## Base class for dedicated exceptions.
    #  @param [in]  Exception   (*Exception*) - Parent class.
    class RemoteMachineException(Exception):
        ## Init function.
        #  @param [in]  message    (*string*) - Error string.
        def __init__(self, message):
            if message:
                self._message = message
            else:
                self._message = None
            super().__init__(RemoteMachine.errorMessage)

        @property
        def message(self):
            return(self._message)

        def __str__(self):
            if self._message is not None:
                return("RemoteMachineException: %s" % self._message)
            else:
                return("RemoteMachineException")

# ----------------------------------------------------------------------------------------------------------------------
# ------------------------------------------- Static and Abstract Methods ----------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------

    ## Remote Machine factory method. Based on the machineName, a new class is instantiated.
    #  @param   [in]    machineName             (*string*) - String workflow identifier (lowercase).
    #  @param   [in]    userName                (*string*) - User name (login).
    #  @param   [in]    treatmentPlanRecord     (*PeeWee object*) - Treatment plan database object.
    #  @rtype   RemoteMachine class | None
    #  @return  None if failure. Instantiated class if success.
    #  @throw   Exception   If the new class could not be instantiated or the class name is not in available subclasses.
    @staticmethod
    def factory(machineName, userName, treatmentPlanRecord):
# ----------------------------------------------------------------------------------------------------------------------
        try:
            subClasses = RemoteMachine.__subclasses__()  # List all subclasses of this class

            for sub in subClasses:  # Check the required class name with subclasses
                if machineName in str(sub):
                    return(sub(treatmentPlanRecord, userName))  # Instantiate a new class and return it
            raise RemoteMachine.RemoteMachineException(RemoteMachine.Errors.MACHINEMISS_ERR.value)
        except Exception as e:
            raise

    ## Requests a remote job's status and parses the output.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def getJobStatus(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Uploads a file to a remote machine.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def uploadFile(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Downloads a file from a remote machine.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def downloadFile(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Submits a remote job to a computational queue.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def submitJob(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Restarts the submitted job.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def restartJob(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Cancels the remote job or jobs.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def cancelJob(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")


    ## Cleans remote disk space.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def cleanRemoteSpace(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Creates folders for results, planning file and submission scripts on the remote machine.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def createFoldersOnRemoteMachine(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")

    ## Function returns information of how many jobs are currently in the queues and what is the maximum number of
    #  submitted jobs.
    #  Abstract method.
    #  @param   self    The object pointer.
    @abstractmethod
    def getSubmittedJobsLimits(self):
# ----------------------------------------------------------------------------------------------------------------------
        raise NotImplementedError("Please implement this method in the concrete class.")


## Implementation of an rsync wrapper taken from fabric.patchwork.transfers.
# It is needed to have rsync installed locally.
#  As only this single method is used, it is not needed to install the whole module.
def rsync(c, source, target, exclude=(), delete=False, strict_host_keys=True, rsync_opts="", ssh_opts=""):
    """
    Convenient wrapper around your friendly local ``rsync``.

    Specifically, it calls your local ``rsync`` program via a subprocess, and
    fills in its arguments with Fabric's current target host/user/port. It
    provides Python level keyword arguments for some common rsync options, and
    allows you to specify custom options via a string if required (see below.)

    For details on how ``rsync`` works, please see its manpage. ``rsync`` must
    be installed on both the invoking system and the target in order for this
    function to work correctly.

    .. note::
        This function transparently honors the given
        `~fabric.connection.Connection`'s connection parameters such as port
        number and SSH key path.

    .. note::
        For reference, the approximate ``rsync`` command-line call that is
        constructed by this function is the following::

            rsync [--delete] [--exclude exclude[0][, --exclude[1][, ...]]] \\
                -pthrvz [rsync_opts] <source> <host_string>:<target>

    :param c:
        `~fabric.connection.Connection` object upon which to operate.
    :param str source:
        The local path to copy from. Actually a string passed verbatim to
        ``rsync``, and thus may be a single directory (``"my_directory"``) or
        multiple directories (``"dir1 dir2"``). See the ``rsync`` documentation
        for details.
    :param str target:
        The path to sync with on the remote end. Due to how ``rsync`` is
        implemented, the exact behavior depends on the value of ``source``:

        - If ``source`` ends with a trailing slash, the files will be dropped
          inside of ``target``. E.g. ``rsync(c, "foldername/",
          "/home/username/project")`` will drop the contents of ``foldername``
          inside of ``/home/username/project``.
        - If ``source`` does **not** end with a trailing slash, ``target`` is
          effectively the "parent" directory, and a new directory named after
          ``source`` will be created inside of it. So ``rsync(c, "foldername",
          "/home/username")`` would create a new directory
          ``/home/username/foldername`` (if needed) and place the files there.

    :param exclude:
        Optional, may be a single string or an iterable of strings, and is
        used to pass one or more ``--exclude`` options to ``rsync``.
    :param bool delete:
        A boolean controlling whether ``rsync``'s ``--delete`` option is used.
        If True, instructs ``rsync`` to remove remote files that no longer
        exist locally. Defaults to False.
    :param bool strict_host_keys:
        Boolean determining whether to enable/disable the SSH-level option
        ``StrictHostKeyChecking`` (useful for frequently-changing hosts such as
        virtual machines or cloud instances.) Defaults to True.
    :param str rsync_opts:
        An optional, arbitrary string which you may use to pass custom
        arguments or options to ``rsync``.
    :param str ssh_opts:
        Like ``rsync_opts`` but specifically for the SSH options string
        (rsync's ``--rsh`` flag.)
    """
    # Turn single-string exclude into a one-item list for consistency
    if isinstance(exclude, str):
        exclude = [exclude]
    # Create --exclude options from exclude list
    exclude_opts = ' --exclude "{}"' * len(exclude)
    # Double-backslash-escape
    exclusions = tuple([str(s).replace('"', '\\\\"') for s in exclude])
    # Honor SSH key(s)
    key_string = ""
    # TODO: seems plausible we need to look in multiple places if there's too
    # much deferred evaluation going on in how we eg source SSH config files
    # and so forth, re: connect_kwargs
    # TODO: we could get VERY fancy here by eg generating a tempfile from any
    # in-memory-only keys...but that's also arguably a security risk, so...
    keys = c.connect_kwargs.get("key_filename", [])
    # TODO: would definitely be nice for Connection/FabricConfig to expose an
    # always-a-list, always-up-to-date-from-all-sources attribute to save us
    # from having to do this sort of thing. (may want to wait for Paramiko auth
    # overhaul tho!)
    if isinstance(keys, str):
        keys = [keys]
    if keys:
        key_string = "-i " + " -i ".join(keys)
    # Get base cxn params
    user, host, port = c.user, c.host, c.port
    port_string = "-p {}".format(port)
    # Remote shell (SSH) options
    rsh_string = ""
    # Strict host key checking
    disable_keys = "-o StrictHostKeyChecking=no"
    if not strict_host_keys and disable_keys not in ssh_opts:
        ssh_opts += " {}".format(disable_keys)
    rsh_parts = [key_string, port_string, ssh_opts]
    if any(rsh_parts):
        rsh_string = "--rsh='ssh {}'".format(" ".join(rsh_parts))
    # Set up options part of string
    options_map = {
        "delete": "--delete" if delete else "",
        "exclude": exclude_opts.format(*exclusions),
        "rsh": rsh_string,
        "extra": rsync_opts,
    }
    options = "{delete}{exclude} -pthrvz {extra} {rsh}".format(**options_map)
    # Create and run final command string
    # TODO: richer host object exposing stuff like .address_is_ipv6 or whatever
    if host.count(":") > 1:
        # Square brackets are mandatory for IPv6 rsync address,
        # even if port number is not specified
        cmd = "rsync {} {} [{}@{}]:{}"
    else:
        cmd = "rsync {} {} {}@{}:{}"
    cmd = cmd.format(options, source, user, host, target)
    return c.local(cmd)