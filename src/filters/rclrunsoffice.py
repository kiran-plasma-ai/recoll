#!/usr/bin/env python3

# Copyright (C) 2025 J.F.Dockes
#
# License: GPL 2.1
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2.1 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

# This is used to encapsulate the soffice conversion function in something which will simply return
# or print out data. Soffice wants to write to a file inside a target directory, which is not
# convenient for what we do.

import sys
import subprocess
import os
import posixpath
import platform
import signal

import rclexecm
from rclexecm import logmsg as _deb
import conftree

_platsys = platform.system()

def findsoffice():
    import rclconfig

    config = rclconfig.RclConfig()
    sofficecmd = config.getConfParam("sofficecmd")
    if sofficecmd:
        if sofficecmd.find('"') != -1:
            sofficecmd = conftree.stringToStrings(sofficecmd)
        else:
            sofficecmd = [sofficecmd,]
    else:
        sofficecmd = [rclexecm.which("soffice"),]
    _deb(f"sofficecmd {sofficecmd}")
    if not sofficecmd or not sofficecmd[0]:
        _deb("sofficecmd not found", 2)
        return None
    if not os.path.isfile(sofficecmd[0]):
        _deb(f"sofficecmd {sofficecmd[0]} is not a file", 2)
        return None
    _deb(f"sofficecmd {sofficecmd}")
    return sofficecmd

def termhandler(sig, stk):
    sys.exit(1)

def _path2fileurl(path):
    if _platsys == "Windows":
        if path[0] == "/":
            # //server/bla ? Is this at all possible ? How many slashes in the final url??
            return "file://" + path
        else:
            # c:/some/path -> file:///c:/some/path
            return "file:///" + path
    else:
        return "file://" + path


class SofficeRunner(object):
    def __init__(self, sofficecmd):
        signal.signal(signal.SIGTERM, termhandler)
        self.tmpdir = rclexecm.SafeTmpDir("rclrsoff")
        # We use a separate soffice configuration to avoid polluting the normal user one. 
        # This is also necessary because simultaneous execs by multithreaded recoll *must*
        # use separate install directories, else errors happen.
        # Windows (2026-10): can't get this to work, tried all syntaxes for UserInstallation. The
        # correct one is supposedly, e.g., -env:UserInstallation=file:///c:/temp/somedir
        # but I get "corrupted bootstrap.ini" probably during USERINS. expansion in there.
        # The Windows indexer is single-threaded, so we could possibly avoid the option. However
        # I also get popups about waiting a printer connection. What a mess.
        # Use --safe-mode on Windows instead.
        if _platsys == "Windows":
            self.cmdbase = sofficecmd + ["--norestore", "--headless", "--safe-mode",
                                         "--convert-to", "html", "--outdir"]
        else:
            sofficeconfig = _path2fileurl(posixpath.join(self.tmpdir.getpath(), "soffice-profile"))
            self.cmdbase = sofficecmd + ["--norestore", "--headless",
                                         f"-env:UserInstallation={sofficeconfig}",
                                         "--convert-to", "html", "--outdir"]

    def runsoffice(self, inpath):
        if isinstance(inpath, bytes):
            inpath = os.fsdecode(inpath)
        self.tmpdir.vacuumdir()
        cmd = self.cmdbase + [self.tmpdir.getpath(), inpath]
        try:
            nenv = os.environ.copy()
            if _platsys == "Windows":
                nenv["TMP"] = self.tmpdir.getpath()
                nenv["TEMP"] = self.tmpdir.getpath()
            else:
                nenv["TMPDIR"] = self.tmpdir.getpath()
            subprocess.check_call(cmd, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  env=nenv)
            infn = os.path.basename(inpath)
            inbase = os.path.splitext(infn)[0]
            htmlfn = os.path.join(self.tmpdir.getpath(), inbase) + ".html"
            if not os.path.exists(htmlfn):
                _deb("rclrunsoffice: HTML file not found after running command", loglevel=2)
                return ""
            return (0, open(htmlfn).read())
        except Exception as ex:
            _deb(f"soffice cmd failed [{cmd}]: {ex}", loglevel=2)
            return (1, "")

if __name__ == "__main__":
    sofficecmd = findsoffice()
    if not sofficecmd:
        print("RECFILTERROR HELPERNOTFOUND soffice")
        sys.exit(1)
    runner = SofficeRunner(sofficecmd)
    status,txt = runner.runsoffice(sys.argv[1])
    sys.stdout.buffer.write(txt.encode('utf-8'))
    sys.exit(status)
