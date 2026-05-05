#!/usr/bin/env python


#############################################
#############################################


#  Our imports
#

#
import configparser
import os

#############################################
#############################################


def f_configFile(i_relPath: str, i_file: str) -> configparser.ConfigParser:

    if not (os.path.exists(os.path.join(i_relPath, i_file))):
        raise FileNotFoundError(
            f"ERROR: Application program INI file not found... {i_relPath}{i_file}"
        )

    l_path = os.path.join(i_relPath, i_file)

    #  The properties file may contain bash array syntax
    #  (e.g. TSERVER_NODES=( ... )) which is not valid INI.
    #  Filter to only lines that configparser can handle.
    #
    with open(l_path, "r") as f:
        l_lines = f.readlines()

    l_clean = []
    l_inArray = False
    for l_line in l_lines:
        l_stripped = l_line.strip()
        if "=(" in l_stripped:
            l_inArray = True
            continue
        if l_inArray:
            if l_stripped == ")" or l_stripped == ")":
                l_inArray = False
            continue
        l_clean.append(l_line)

    #  The file has no INI section header (because bash can't
    #  handle [database]).  Inject one so configparser is happy.
    #
    r_configFile = configparser.ConfigParser()
    r_configFile.read_string("[database]\n" + "".join(l_clean))

    return r_configFile
