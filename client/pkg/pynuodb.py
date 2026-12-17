# (C) Copyright NuoDB, Inc. 2019-2026  All Rights Reserved.
#
# Add the nuodb-python client

import os
import shutil
import zipfile

from client.artifact import PyPIMetadata, Artifact
from client.package import Package
from client.stage import Stage
from client.utils import Globals, rmdir, mkdir, rmfile, getcontents
from client.bundles import Bundles


class PyNuodbPackage(Package):
    """Add the NuoDB nuodb-python client."""

    __PKGNAME = 'pynuodb'
    __PUREDEPS = [('tzlocal', '5.3.1'), ('jdcal', None)]
    __WINDEPS = [('tzdata', None)]
    __PLATFORMS = {'lin-x64': '.manylinux_2_17_x86_64.whl',
                   'lin-arm64': '.manylinux_2_17_aarch64.whl',
                   'win-x64': '-win_amd64.whl'}

    def __init__(self):
        super(PyNuodbPackage, self).__init__(self.__PKGNAME)
        self._file = None
        self._wheels = []

        self.staged = [Stage(self.__PKGNAME,
                             title='Python Driver (pynuodb)',
                             requirements='Python 3.9 or later',
                             bundle=Bundles.CLIENT,
                             package=self.__PKGNAME,
                             notes="""
    This is a pure-Python build of the driver without its compiled
    accelerator module.  For the best performance, install the driver from
    PyPI instead, which provides the accelerator and the cryptography package:
        python -m pip install pynuodb
    Alternatively, install only the Python cryptography package:
        python -m pip install cryptography
""")]
        # There's only one, make it simple
        self.stage = self.staged[0]

    def download(self):
        pypi = PyPIMetadata(self.__PKGNAME, extension=self.__PLATFORMS[Globals.target])
        self.set_repo(pypi.friendlytitle, pypi.friendlyurl)
        self.setversion(pypi.version)

        deps = list(self.__PUREDEPS)
        if Globals.target.startswith('win'):
            deps += self.__WINDEPS

        metas = [pypi] + [PyPIMetadata(name, extension='-none-any.whl', version=version)
                          for name, version in deps]
        self._wheels = []
        for meta in metas:
            wheel = Artifact(self.name, os.path.basename(meta.pkgurl), meta.pkgurl)
            wheel.update()
            self._wheels.append(wheel)

    def unpack(self):
        rmdir(self.pkgroot)
        mkdir(self.pkgroot)
        for wheel in self._wheels:
            with zipfile.ZipFile(wheel.path) as whl:
                whl.extractall(self.pkgroot)

        pkgdir = os.path.join(self.pkgroot, self.__PKGNAME)
        for f in os.listdir(pkgdir):
            if f.startswith('_fetch.') and not f.endswith('.py'):
                rmfile(os.path.join(pkgdir, f))

    def install(self):
        files = os.listdir(self.pkgroot)

        site = os.path.join('etc', 'python', 'site-packages')

        self.stage.stage(site, files, ignore=shutil.ignore_patterns('*.pyc', '*.pyo'))

        # We don't want to list all the pip-installed site-lisp package content
        for pth in files:
            if 'pynuodb' not in pth:
                self.stage.omitcontents.append(os.path.join(site, pth))
                for f in getcontents(os.path.join(self.pkgroot, pth)):
                    self.stage.omitcontents.append(os.path.join(site, pth, f))

        # But, add the site-package root elements to the contents output
        for pth in files:
            if ('pynuodb' not in pth and 'dist-info' not in pth
                    and 'egg-info' not in pth and not pth.endswith('.pyc')):
                self.stage.extracontents.append(os.path.join(site, pth))


# Create and register this package
PyNuodbPackage()
