#!/usr/bin/env python3

# By: Matthew Bourn
# On: 2024-04-01
# Create a csv and json timeline using Eric Zimmermans's EvtxeCmd tool
# It also creates a timeline and logon summary using Hayabusa
# It will only work with the directory structure created by CyLR when it
# collects artifacts.
# For input select the folder ABOVE the "C" folder created by CyLR.

import os
import re
import sys
import argparse
import subprocess

import logging as log

from zipfile import ZipFile

##### Vars #####
bang = '[!] '
plus = '[+] '
pwd7z = '-pinfected'
pathEZ = './EvtxeCmd/EvtxECmd.dll'
appName = 'quickTL-evtx.log'
pathHaya = './Hayabusa//hayabusa'
pathEZLogs = os.getcwd()+'/logs/'

##### Funcs #####
def die(msg, log=''):
    msg = bang+msg
    print(msg)
    if log:
        log.error(msg)
    exit(1)

def info(msg, log=''):
    msg = plus+msg
    print(msg)
    if log:
        log.info(msg)

def warn(msg, log=''):
    msg = bang+msg
    print(msg)
    if log:
        log.warning(msg)

## Unzip func
def fileUnZip(iFile, outDir):
    info('Unzipping file: {}'.format(iFile))
    try:
        with ZipFile(iFile,'r') as z:
            zInfo = z.infolist()
            for zi in zInfo:
                zfname = zi.filename.split('/')[-1]
                zfpath = '/'.join(zi.filename.split('/')[:-1])
                if sys.getsizeof(zfname) > 200:
                    warn('File name too long for linux systems.', log)
                    warn('Original name: {}'.format(zfname), log)
                    fa = zfname[:30]
                    fb = zfname[-30:]
                    fNew = zfpath+'/'+ fa +'--SNIPPED-NAME-TOO-LONG--'+ fb
                    warn('Changed to: {}'.format(fNew), log)
                    zi.filename = fNew

                if os.path.exists(outDir+'/'+zi.filename):
                    warn('Target file "{}" already exists. Skipping.'.format(outDir+'/'+zi.filename), log)
                else:
                    z.extract(zi,outDir)
                    #info('Extracting file: {}'.format(outDir+'/'+f), log)
    except Exception as e:
        warn('Cannot open file {}. Please remediate manually. Quittig.'.format(iFile), log)
        die('Reason: {}'.format(e), log)

## 7z extract with password
def fileUn7z(iFile):
    info('Uncompressing file: {}'.format(iFile))
    iFileName = iFile.split('/')[-1]
    res = subprocess.run(['7z', 'l', iFile, '-ba', pwd7z], capture_output=True, text=True)
    if res.stderr:
        die('Failed to read file list from {}.  Reason: {}'.format(iFile, res.stderr))

    listFiles = res.stdout.split('\n')
    listFiles = list(filter(None, listFiles))

    listPathIn = iFile.split('/')[:-1]
    pathIn = '/'.join(listPathIn).rstrip('/')
    
    for file in listFiles:
        f = re.sub(r'\s+', ' ', file).split(' ')[-1]
        info('Extracting file: {}'.format(pathIn+'/'+f))
        if os.path.exists(pathIn+'/'+f):
            if args.in_file:
                warn('File {} already exists. Continuing.'.format(pathIn+'/'+f))
                return [pathIn+'/'+f]
            else:
                warn('File {} already exists. Skipping.'.format(pathIn+'/'+f))
        else:
            info('extracting file {}'.format(f))
            res = subprocess.run(['7z', 'e', iFile, '-o'+pathIn, f, pwd7z])
            
            # Test file for the taint of Chaos ... I mean corruption
            try:
                info('Testing extracted file {} for corruption.'.format(pathIn+'/'+f))
                with ZipFile(pathIn+'/'+f, 'r') as z:
                    res = z.testzip()
                    if res != None:
                        die('Extracted zip file {} is corrupt.  Please manually remediate and try again.  Quitting.'.format(pathIn+'/'+f))
                info('{} is a valid .zip file.  Continuing.'.format(pathIn+'/'+f))
            except Exception as e:
                warn('Cannot open file {}. Please remediate manually.  Quitting.'.format(iFile))
                die('Reason: {}'.format(e))
    ## END DEF

## Confirm all the required pieces are present
def initSanityCheck(pathOut, pathHaya, pathEZ):
    ## Confirm executables files exist
    if os.path.exists(pathHaya):
        info('Found Hayabusa binary, continuing.')
    else:
        die('Unable to locate the Hayabusa binary. Expected file name is "hayabusa".\n{}It should be in a subdir below this script named Hayabusa along with its supporting files. Quitting.'.format(bang))

    if os.path.exists(pathEZ):
        info('Found EZ Tools\' EvtxECmd.dll, continuing.')
    else:
        die('Unable to locate EvtxECmd.dll.\n{}It should be in a subsir below this script named "EvtxeCmd". Quitting.'.format(bang))

    ## Confirm the output dir exists
    if os.path.exists(pathOut):
        info('Found output dir {}, continuing.'.format(pathOut))
    else:
        die('The output path {} does not exist.\n{}\tPlease check your path and try again. Quitting!'.format(pathOut, bang))

    info('Sanity check complete')

## Process only a single directory of prevously extracted CyLR dump files
def preProcessing(fileIn, pathOut, l=''):
    results = {}

    ## Convert relative paths to absolute
    try:
        fileIn = os.path.abspath(fileIn)
        pathOut = os.path.abspath(pathOut)
    except Exception as e:
        warn('Failed to convert relative input and/or output paths to absolute. Please review and resolve')
        warn('Reason: '+str(e))
        warn('Skipping file {}.'.format(fileIn))
        return 'skip'

    ## Conirm source file exists
    if os.path.exists(fileIn):
        info("Found input path {}, continuing.".format(fileIn))
    else:
        warn('Path to the input file, {}, does not exist.\n{}\tPlease check your path and try again. Skipping!'.format(fileIn,bang))
        return 'skip'

    ## Set paths and unique file output dir name
    nameHost = fileIn.split('/')[-1].replace('.zip','').replace('.7z','')
    pathOutHost = pathOut+'/'+nameHost

    ## Create output dir if it does not already exist
    try:
        os.mkdir(pathOutHost)
    except Exception as e:
        warn('Failed to make output dir {}'.format(pathOutHost))
        warn('Reason: {}'.format(str(e)))
    
    ## Find the C directory regardless of capitalization
    if [x for x in os.listdir(pathOutHost) if x.lower() == 'c']:
        warn('{} contains a "C" directory.'.format(pathOutHost))
        warn('Skipping file {}'.format(fileIn))
        return 'skip'
    else:
        info('{} does not contain a "C" directory.  Continuing.'.format(pathOutHost))

    ## Start logger
    log.basicConfig(format='%(asctime)s | %(levelname)s | %(message)s', filename=pathOutHost+'/'+appName, level=log.INFO, datefmt='%Y-%m-%d %H:%M:%S')
    info('Recording events to file: {}'.format(pathOutHost+'/'+appName))

    results['fileIn'] = fileIn
    results['pathOutHost'] = pathOutHost
    results['nameHost'] = nameHost
    return results
    ## End DEF

def hayaTLCsv(argsHayaTLCsv):
    info('Starting Hayabusa CSV timeline creation.', log)
    try:
        res = subprocess.run(argsHayaTLCsv, capture_output=True, text=True)
    except Exception as e:
        warn('Failed to create Hayabusa CSV timeline', log)
        warn('Reason: {}'.format(str(e)), log)
        warn('Skipping module.', log)
        return 1

    info(res.stdout, log)
    info('Done', log)
    if res.stderr:
        errs = ''
        for e in res.stderr.split('\n'):
            errs+= bang+' '+e+'\n'
        errs = errs[:-1]
        warn('Creation of the Hayabusa logon summary completed with errors. See below.', log)
        warn('Reason: \n{}'.format(errs), log)
    ## End DEF

def hayaTLJson(argsHayaTLJson):
    info('Starting Hayabusa JSON timeline creation.', log)
    try:
        res = subprocess.run(argsHayaTLJson, capture_output=True, text=True)
    except Exception as e:
        warn('Failed to create Hayabusa JSON timeline', log)
        warn('Reason: {}'.format(str(e)), log)
        warn('Skipping module.', log)
        return 1

    info('Done', log)
    if res.stderr:
        errs = ''
        for e in res.stderr.split('\n'):
            errs+= bang+' '+e+'\n'
        errs = errs[:-1]
        warn('Creation of the Hayabusa logon summary completed with errors. See below.', log)
        warn('Reason: \n{}'.format(errs), log)
    ## End DEF

def hayaSumLogon(argsHayaLogon, nameHost):
    info('Starting Hayabusa logon summay creation.', log)
    try:
        res = subprocess.run(argsHayaLogon, capture_output=True, text=True)
    except Exception as e:
        warn('Failed to create Hayabusa logon summary', log)
        warn('Reason: {}'.format(str(e)), log)
        warn('Skipping module.', log)
        return 1

    info('Done', log)
    if res.stderr:
        errs = ''
        for e in res.stderr.split('\n'):
            errs+= bang+' '+e+'\n'
        errs = errs[:-1]
        warn('Creation of the Hayabusa logon summary completed with errors. See below.', log)
        warn('Reason: \n{}'.format(errs), log)

    ## Rename Hayabusa logon summary files
    info('Renaming Hayabusa Logon Summary files', log)
    fnameHayaLogon = nameHost +'_logon'
    fNameHayaLogonF = 'sum_logon_haya_fail_'+ nameHost +'.csv'
    fNameHayaLogonS = 'sum_logon_haya_succ_'+ nameHost +'.csv'

    if os.path.exists(pathOutHost+'/'+fnameHayaLogon+'-failed.csv'):
        os.rename(pathOutHost+'/'+fnameHayaLogon+'-failed.csv', pathOutHost+'/'+fNameHayaLogonF)
    else:
        warn('Source file {} does not exist.  Cannot rename.'.format(pathOutHost+'/'+fnameHayaLogon+'-failed.csv'), log)

    if os.path.exists(pathOutHost+'/'+fnameHayaLogon+'-successful.csv'):
        os.rename(pathOutHost+'/'+fnameHayaLogon+'-successful.csv', pathOutHost+'/'+fNameHayaLogonS)
    else:
        warn('Source file {} does not exist.  Cannot rename.'.format(pathOutHost+'/'+fnameHayaLogon+'-sucessful.csv'), log)

        
    if os.path.exists(pathOutHost+'/'+fnameHayaLogon):
        info('Deleting empty logon file {}'.format(pathOutHost+'/'+fnameHayaLogon), log)
        os.remove(pathOutHost+'/'+fnameHayaLogon)
    info('All tasks for file {} are complete.'.format(nameHost), log)
    ## End DEF

def ezEvtxeCmd(argsEZ):
    info('Starting EZ Tools CSV and JSON timeline creation.', log)
    res = subprocess.run(argsEZ, capture_output=True, text=True)
    info('Done.  Please see the logs for verbose output, including any errors.', log)
    log.info(res.stdout)
    if res.stderr:
        warn('Creation of the EZ Tools CSV and JSON timelines completed with errors. See below.', log)
        warn(res.stderr, log)
    ## End DEF

## Clean up: Remove EvtxECmd.dll log files if present
def cleanup_ezEvtxECmd(pathEZLogs):
    if os.path.exists(pathEZLogs):
        fileList = os.listdir(pathEZLogs)
        info('Deleting unneeded EvtxECmd log files in {}.'.format(pathEZLogs),log)
        for file in fileList:
            os.remove(pathEZLogs+'/'+file)

        info('Deleting unneeded directory {}.'.format(pathEZLogs),log)
        os.rmdir(pathEZLogs)
        info('Done',log)
    ## End DEF

def buildToolArgs(fileIn, pathOut, nameHost):
    ## Set output file names
    fNameEzCsv = 'timeline_ez_'+ nameHost +'.csv'
    fNameEzJson = 'timeline_ez_'+ nameHost +'.json'

    fNameHayaTlCsv = 'timeline_haya_'+ nameHost +'.csv'
    fNameHayaTlJson = 'timeline_haya_'+ nameHost +'.json'
    fNameHayaTlJsonOut = 'timeline_haya_'+ nameHost +'.out'

    fnameHayaLogon = nameHost +'_logon'
    fNameHayaLogonF = 'sum_logon_haya_fail_'+ nameHost +'.csv'
    fNameHayaLogonS = 'sum_logon_haya_succ_'+ nameHost +'.csv'

    ## Walk the dir path to find the evtx files regardless of capitalization
    c = [x for x in os.listdir(pathOut) if x.lower() == 'c'][0]
    pathEvtx = pathOut +'/'+  c
    win = [x for x in os.listdir(pathEvtx) if x.lower() == 'windows'][0]
    pathEvtx+= '/'+win
    sys32 = [x for x in os.listdir(pathEvtx) if x.lower() == 'system32'][0]
    pathEvtx+= '/'+sys32
    winevt = [x for x in os.listdir(pathEvtx) if x.lower() == 'winevt'][0]
    pathEvtx+= '/'+winevt
    evtlogs = [x for x in os.listdir(pathEvtx) if x.lower() == 'logs'][0]
    pathEvtx+= '/'+evtlogs

    if not os.path.exists(pathEvtx):
        warn('Unable to find path to evtx files',log)
        warn('Tried this path: {}'.format(pathEvtx), log)
        warn('Skipping {}'.format(fileIn), log)
        return 'skip'

    info('Checking {} for evtx files'.format(pathEvtx), log)
    skip = True
    evtxFiles = os.listdir(pathEvtx)
    for e in evtxFiles:
        if e.lower().endswith('.evtx'):
            info('Evtx files found.  Evtx file dir set to {}'.format(pathEvtx), log)
            skip = False
            break

    if skip == True:
        warn('Evtx files were not found in {}'.format(pathEvtx), log)
        warn('Please remediate manually.  Skipping file {}.'.format(fileIn), log)
        return 'skip'

    ## Build subprocess execution args
    results = {}
    results['argsEZEvtxeCmd'] = ['dotnet', 'EvtxeCmd/EvtxECmd.dll', '-d', pathEvtx+'/', '--maps', 'EvtxeCmd/Maps/', '--csv', pathOut, '--csvf', fNameEzCsv, '--json', pathOut, '--jsonf', fNameEzJson]
    results['argsHayaLogon'] = ['Hayabusa/hayabusa', 'logon-summary', '-d', pathEvtx+'/', '-o', pathOut+'/'+fnameHayaLogon]
    results['argsHayaTLCsv'] = ['Hayabusa/hayabusa', 'json-timeline', '-r', './Hayabusa/rules/', '--no-wizard', '-x', '-d', pathEvtx+'/' ,'-o', pathOut+'/'+fNameHayaTlCsv ]
    results['argsHayaTLJson'] = ['Hayabusa/hayabusa', 'json-timeline', '-r', './Hayabusa/rules/', '--no-wizard', '-x', '-d', pathEvtx+'/' ,'-o', pathOut+'/'+fNameHayaTlJson ]

    return results
    ## END DEF

################################
############# MAIN #############
################################

## Set args
parser = argparse.ArgumentParser()
g0 = parser.add_argument_group('Input Sources', 'Valid sources include a .7z file containing a .zip, a .zip, a directory full of .7z and/or .zip,\nor a directory containing the extracted contents of a single CyLR dump.\n-o/--out-dir is required for all options except for -d/--in-dir.')
g0_me = g0.add_mutually_exclusive_group(required=True)

parser.add_argument('-o','--out-dir', type=str, help='Directory where you want the output to go. This is ignored if using -d/--in-dir.')

g0_me.add_argument('-b','--bulk', type=str, help='Directory containing multiple CyLR dump files. Can be both encrypted .7z and .zip files.')
g0_me.add_argument('-d','--in-dir', type=str, help='Directory in which you find the "C" directory which contains a previously extracted CyLR dump.  This directory MUST be named after the host from which the CyLR dump came.')
g0_me.add_argument('-f','--in-file', type=str, help='Location of the compressed file containing the CyLR dump.')

## Parse args
args = parser.parse_args()
if (args.bulk or args.in_file) and not args.out_dir:
    die('If you set a dump file, or directory full of dump files, as the input you must also set the output directory with -o/--out-dir')

if not args.in_dir:
    pathOut = args.out_dir.rstrip('/')

## For bulk extraction and analysis
if args.bulk:
    if os.path.exists(args.bulk):
        inPath = args.bulk.rstrip('/')
        files = os.listdir(inPath)
        filesIn = []
        for f in files:
            filesIn.append(inPath+'/'+f)
    else:
        die('Path to bulk dump directory does not exist.  Please try again. Quitting.')
    dirListOld = os.listdir(inPath)

## For extraction and analysis of a single compressed file
elif args.in_file:
    inPath = '/'.join(args.in_file.split('/')[:-1]).rstrip('/')
    filesIn = [args.in_file.rstrip('/')]
    dirListOld = os.listdir(inPath)

## For analysis of previously extracted dump
elif args.in_dir:
    pathOutHost = args.in_dir.rstrip('/')
    nameHost = pathOutHost.split('/')[-1]

    ## Convert relative paths to absolute
    try:
        pathOutHost = os.path.abspath(pathOutHost)
    except Exception as e:
        warn('Failed to convert relative input and/or output paths to absolute. Please review and resolve')
        warn('Reason: '+str(e))
        warn('Attempting to continue with relative paths for {}.'.format(pathOutHost))
        
    ## Start logger
    log.basicConfig(format='%(asctime)s | %(levelname)s | %(message)s', filename=pathOutHost+'/'+appName, level=log.INFO, datefmt='%Y-%m-%d %H:%M:%S')
    info('Recording events to file: {}'.format(pathOutHost+'/'+appName))

    ## Build tool args
    info('===== Starting {} dump analysis ====='.format(nameHost), log)
    toolArgs = buildToolArgs(pathOutHost, pathOutHost, nameHost)
    if toolArgs == 'skip':
        exit(1)

    ## Run EZ Tools
    ezEvtxeCmd(toolArgs['argsEZEvtxeCmd'])

    ## Run Hayabusa tasks
    hayaTLCsv(toolArgs['argsHayaTLCsv'])
    hayaTLJson(toolArgs['argsHayaTLJson'])
    hayaSumLogon(toolArgs['argsHayaLogon'], nameHost)

    ## Cleanup
    cleanup_ezEvtxECmd(pathEZLogs)

    info('===== Finished analyzing {} ====='.format(nameHost), log)
    exit(0)


## Confirm the basic components are where we expect them to be
initSanityCheck(pathOut, pathHaya, pathEZ)

## Extract all .7z files first
for fileIn in filesIn:
    if fileIn.endswith('.zip'):
        continue

    ## Convert relative paths to absolute
    info('===== Extracting {} ====='.format(fileIn))
    try:
        fileIn = os.path.abspath(fileIn)
    except Exception as e:
        warn('Failed to convert relative input and/or output paths to absolute. Please review and resolve')
        warn('Reason: '+str(e))
        warn('Skipping file {}.'.format(fileIn))
    res = fileUn7z(fileIn)

## Get directory listing that includes the newly extracted zip files
info('Building list of .zip files to extract')
if args.in_file.endswith('.zip'):
    filesIn = [args.in_file]

elif args.in_file:
    if type(res) == list:
        filesIn = res
    else:
        inPath = '/'.join(args.in_file.split('/')[:-1])
        dirListNew = os.listdir(inPath)
        filesIn = [inPath+'/'+f for f in dirListNew if f not in dirListOld and f.endswith('.zip')]

elif args.bulk:
    inPath = args.bulk.rstrip('/')
    dirListNew = os.listdir(inPath)
    filesIn = [inPath+'/'+f for f in dirListNew if f not in dirListOld and f.endswith('.zip')]

if filesIn:
    info('.zip files to extract: {}'.format(str(filesIn)))
else:
    die('No new .zip files found to extract')

##### Extract new .zip files and analyze dumps #####
for fileIn in filesIn:
    if fileIn.endswith('.7z'):
        continue

    ## Pre Processing
    res = preProcessing(fileIn, pathOut)
    if res == 'skip':
        continue

    fileIn = res['fileIn']
    pathOutHost = res['pathOutHost']
    nameHost = res['nameHost']

    ## If it's a .zip, extract the files
    if fileIn.endswith('.zip'):
        info('===== Extracting {} ====='.format(fileIn))
        # If output dir exists, make sure there isn't a CyLR dump present
        if os.path.exists(pathOutHost):
            warn('Output dir {} already exists.  Checking for contents.'.format(pathOutHost), log)
            if 'C' in os.listdir(pathOutHost):
                warn('{} contains a directory named "C".  Skipping {}.'.format(pathOutHost, fileIn), log)
                continue
            else:
                info('{} does not contain a directory named "C".'.format(pathOutHost), log)
        else:
            # If it doesn't exist create it
            os.makedirs(pathOutHost)

        # Begin extraction
        info('Extracting {} to {}'.format(fileIn, pathOutHost), log)
        fileUnZip(fileIn, pathOutHost)
    else:
        warn('File {} is neither .7z nor .zip. Skipping.'.format(fileIn), log)
        continue

    ## Build tool args
    info('===== Starting {} dump analysis ====='.format(nameHost), log)
    toolArgs = buildToolArgs(fileIn, pathOutHost, nameHost)
    if toolArgs == 'skip':
        continue

    ## Run EZ Tools
    ezEvtxeCmd(toolArgs['argsEZEvtxeCmd'])

    ## Run Hayabusa tasks
    hayaTLCsv(toolArgs['argsHayaTLCsv'])
    hayaTLJson(toolArgs['argsHayaTLJson'])
    hayaSumLogon(toolArgs['argsHayaLogon'], nameHost)

    ## Cleanup
    cleanup_ezEvtxECmd(pathEZLogs)

    info('===== Finished analyzing {} ====='.format(fileIn), log)
    ##### END MAIN LOOP #####

info('=================================================================================', log)
info('============================== ALL TASKS COMPLETED ==============================', log)
info('=================================================================================', log)


