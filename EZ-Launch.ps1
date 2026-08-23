# By: Matthew Bourn
# On: 2023-07-04
# <A9>: GNU GPLv3
# Do: at your own risk; copy, modify, share, give me a nod.  Don't sell.
# This script will launch a subset of Eric Zimmerman tools sequentially
# It will only work with the directory structure created by CyLR when it
# collects artifacts.
# No arguments are needed.
# For input select the folder ABOVE the "C" folder created by CyLR.

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

<##### VARIABLES #####>
$rla           = $False
$arrToolErr    = @()
$diagTitle     = "Bulk EZ Tool Launcher"
$argsTmpl      = "-XXFLAGXX XXSRCXX --csv XXOUTXX"

$pathAmcache   = "\C\Windows\appcompat\Programs\Amcache.hve"
$pathAppCompat = "\C\Windows\System32\config\SYSTEM"
$pathEvtxECmd  = "\C\Windows\System32\winevt\logs"
$pathJLE       = "\C\Users\"
$pathLogFile   = "\C\`$LogFile"
$pathMFT       = "\C\`$MFT"
$pathRUCache   = "\C\Windows\AppCompat\Programs\RecentFileCache.bcf" 
$pathPE        = "\C\Windows\Prefetch\"
$pathRB        = "\C\`$Recycle.Bin\"
$pathSBE       = "\C\"
$pathSQLE      = "\C\"
$pathSrum      = "\C\Windows\System32\sru\"
$pathSum       = "\C\Windows\System32\LogFiles\SUM\"

<##### FUNCTIONS #####>
Function Start-Browswer-Folder ($msg) {
    $FolderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog
    $FolderBrowser.Description = $msg 
    $FolderBrowser.ShowNewFolderButton = $true
    $FolderBrowser.RootFolder = "Desktop"

    $btnPressed = $FolderBrowser.ShowDialog()

    if ($btnPressed -eq "Cancel"){
        return $btnPressed
    }
    return $FolderBrowser.SelectedPath
}

Function Start-Diag-Intro {
    $introBody = "Welcome To The Bulk EZ Tool Launcher"
    $introTitle = $diagTitle
    $introButton = 'OkCancel'
    $resIntro = [System.Windows.Forms.MessageBox]::Show($introBody,$introTitle,$introButton)
    return $resIntro
}

Function Start-Diag-Tools ($tools) {
    $listTools = $([String]::Join(([Convert]::ToChar(10)).ToString(), $tools))
    $diagBody = "The following tools are available:`n`n" + $listTools
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'Ok'
    $resDiag = [System.Windows.Forms.MessageBox]::Show($diagBody,$diagTitle,$diagButton)
    return
}

Function Start-Diag-OK ($msg) {
    $diagBody = $msg
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'OK'
    $resDiag = [System.Windows.Forms.MessageBox]::Show($diagBody,$diagTitle,$diagButton)
    return $resDiag
}

Function Start-Diag-YesNo ($msg) {
    $diagBody = $msg
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'YesNo'
    $resDiag = [System.Windows.Forms.MessageBox]::Show($diagBody,$diagTitle,$diagButton)
    return $resDiag
}

Function Start-Diag-YesNoCan ($msg) {
    $diagBody = $msg
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'YesNoCancel'
    $resDiag = [System.Windows.Forms.MessageBox]::Show($diagBody,$diagTitle,$diagButton)
    return $resDiag
}

Function Cant-Find-File ($path) {
    $fName = Split-Path $path -leaf
    $fPath = Split-Path $path -parent
    $diagMsg = "Unable to find " +$fName+ " at expected location.`nExpected path: " +$fPath
    $diagMsg+= "`n`nRetry: Manually select`nCancel: Skip tool"
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'RetryCancel'
    $btnPressed = [System.Windows.Forms.MessageBox]::Show($diagMsg,$diagTitle,$diagButton)
    if ($btnPressed -eq "Cancel"){
        return "SKIP"
    }Else{
        $FileBrowser = New-Object System.Windows.Forms.OpenFileDialog 
        $FileBrowser.SelectedPath = $fPath
        $FileBrowser.Description = "Please locate the file: " +$fName
        $pathToFile = $FileBrowser.ShowDialog()
        if ($pathToFile -eq "Cancel"){
            exit
        }
        return $pathToFile
    }
}

Function Cant-Find-Folder ($path) {
        
    $diagMsg = "Unable to find the folder: " +$path
    $diagMsg+= "`n`nRetry: Manually select`nCancel: Skip tool"
    $diagTitle = "Bulk EZ Tool Launcher"
    $diagButton = 'RetryCancel'
    $btnPressed = [System.Windows.Forms.MessageBox]::Show($diagMsg,$diagTitle,$diagButton)
    if ($btnPressed -eq "Cancel"){
        return "SKIP"
    }Else{
        $FolderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog
        $FolderBrowser.RootFolder = "Desktop"
        $FolderBrowser.Description = "Please locate the folder: " +$path
        $FolderBrowser.ShowNewFolderButton = $true
        $btnPressed = $FolderBrowser.ShowDialog()
        if ($btnPressed -eq "Cancel"){
            exit
        }
        return $FolderBrowser.SelectedPath
    }
}

Function Tool-Gen ($tool, $pathS, $pathD, $rla){
    # TODO - Test if out sub dir already exists and rename
    
    # Get path to clean hives
    $pathCleanHives = Get-ChildItem $pathD -Filter "*clean-hives*" -Recurse
    if (-not $pathCleanHives -and $rla){
        $diagMsg = "Could not find the folder with the cleaned hives.  Would you like to manually find them or use the dirty hives?"
        $diagMsg+= "`nYes: Manually select the folder containing 'C'"
        $diagMsg+= "`nNo: Use the dirty hives"
        $resHivesNotFound = Start-Diag-YesNo($diagMsg)
        if ($resHivesNotFound -eq "Yes"){
            $diagMsg = "Please select the folder containing 'C' which contains the cleaned hives.`nClick Cancel to use the dirty hives."
            $pathCleanHives = Start-Browswer-Folder($diagMsg)
            if ($pathCleanHives -eq "Cancel"){
                $rla = $False
            }
        }else {
            $rla = $False
        }
    }

    # Create tool output subdir
    $pathSubDir = $pathD + "\" + $tool
    $exists = Test-Path $pathSubDir
    if ($exists){
        $diagMsg = "The output folder for this tool already exists:`n"
        $diagMsg+= $pathSubDir
        $diagMsg+= "`nWould you like to delete it?`n`n"
        $diagMsg+= "Yes: Delete the folder and continue`n"
        $diagMsg+= "No: Rename old folder`n"
        $diagMsg+= "Cancel: Exit program"
        $btnPress = Start-Diag-YesNoCan $diagMsg
        switch($btnPress){
            "Yes"{
                Remove-Item $pathSubDir -Recurse
                $dontPrint = New-Item -Path $pathSubDir -ItemType Directory
            }
            "No"{
                $tStamp = Get-Date -UFormat "%Y-%m-%dT%R"
                $fileRenamed = $pathSubDir.Split("\")[-1] + "_prior_"+ $tStamp.Replace(":","")
                Rename-Item -Path $pathSubDir -NewName $fileRenamed
                $dontPrint = New-Item -Path $pathSubDir -ItemType Directory
            }
            "Cancel"{
                Exit
            }
        }
    }    

# Create args string
    # "-XXFLAGXX XXSRCXX --csv XXOUTXX"
    $strArgs = $argsTmpl
    switch ($tool){
        "AmcacheParser"{
            if ($rla){
                $pathTgt = $pathCleanHives + $pathAmcache
            }else{
                $pathTgt = $pathS + $pathAmcache
            }
            $ForD = "f"
        }
        "AppCompatCacheParser"{
            if ($rla){
                $pathTgt = $pathCleanHives + $pathAppCompat
            }else{
                $pathTgt = $pathS + $pathAppCompat
            }
            $ForD = "f"
        }
        "EvtxECmd"{
            $pathTgt = $pathS + $pathEvtxECmd
            $ForD = "d"
        }
        "JLECmd"{
            $pathTgt = $pathS + $pathJLE
            $ForD = "d"
        }
        "MFTECmd"{
            $pathTgt = $pathS + $pathMFT
            $ForD = "f"
        }
        "PECmd"{
            $pathTgt = $pathS + $pathPE
            $ForD = "d"
        }
        "RBCmd"{
            $pathTgt = $pathS + $pathRB
            $ForD = "d"
        }
        "RecentFileCacheParser"{
            $pathTgt = $pathS + $pathRUCache
            $ForD = "f"
        }
        "SBECmd"{
            if ($rla){
                $pathTgt = $pathCleanHives + $pathSBE
            }else{
                $pathTgt = $pathS + $pathSBE
            }
            $ForD = "d"
        }
        "SQLECmd"{
            $pathTgt = $pathS + $pathSQLE
            $ForD = "d"
        }
        "SrumECmd"{
            $pathTgt = $pathS + $pathSrum
            $ForD = "d"
        }
        "SumECmd"{
            $pathTgt = $pathS + $pathSum
            $ForD = "d"
        }
        default {
            $msg = "There are no predefined args for the tool " + $tool + ", `nplease remove it from the directory with this script or define some args for it. `nSkipping tool."
            Start-Diag-OK ($msg)
            continue
        }
    }

    # Test that target artifact(s) exist(s)
    if ($ForD -eq "f"){
        $exists = Test-Path -path $pathTgt -pathtype leaf
        if ($exists -eq $False){
            $pathTgt = Cant-Find-File($pathTgt)
            if ($pathTgt -eq "SKIP"){ return "SKIP"}
        }
    } else {
        $exists = Test-Path -path $pathTgt
        if ($exists -eq $False){
            $pathTgt = Cant-Find-Folder($pathTgt)
            if ($pathTgt -eq "SKIP"){ return "SKIP"}
        }
    }
    if ($pathTgt -eq "SKIP"){ return "SKIP" }

    # Set command arguments
    $strArgs = $strArgs.replace("XXFLAGXX", $ForD)
    $strArgs = $strArgs.replace("XXSRCXX", $pathTgt)
    $strArgs = $strArgs.replace("XXOUTXX", $pathSubDir)

    # Handle non-standard command arguments
    switch ($tool){
        "MFTECmd"{
            # Also dump resident files
            $strArgs+= " --dr"
        }
        "JLECmd"{
            # Minimal stdout to speed up process
            $strArgs+= " -q "
        }
        "EvtxECmd"{
            # Since we're getting all files in the dir, the command is non-standard
            $strArgs+= " --csvf timeline_ez_.csv"

        }
    }

    # Create params
    $exe = $tool.ToString() + ".exe"
    $dirCurr = $PSScriptRoot
    $workingDir = $dirCurr +"\"+ $tool

    $params = @{
        Wait = $true
        PassThru = $true
        FilePath = $exe 
        WindowStyle = "Normal"
        ArgumentList = $strArgs
        WorkingDirectory = $workingDir 
    }

    # Make sure exe is where it should be
    $pathToExec = $workingDir +"\"+ $exe
    $exists = Test-Path -path $pathToExec -pathtype leaf
    if ($exists -eq $False){
        $pathToExec = Cant-Find-File($pathToExec)
    }

    # Lauch tool
    $objProc = Start-Process @params
    if ($objProc -ne 0){
        $arrToolErr += $exe
    }
}

Function Tool-RLA ($path, $pathD) {
    # TODO - Test if out sub dir already exists and rename
    # Create tool output subdir
    Write-Host "Path: " $path
    Write-Host "PathD: " $pathD

    $pathSubDir = $pathD + "\clean-hives"
    Write-Host "PathSubDir: " $pathSubDir

    $exists = Test-Path $pathSubDir
    if ($exists){
        $diagMsg = "The output folder for this tool already exists:`n"
        $diagMsg+= $pathSubDir
        $diagMsg+= "`nWould you like to delete it?`n`n"
        $diagMsg+= "Yes: Delete the folder and continue`n"
        $diagMsg+= "No: Rename old folder`n"
        $diagMsg+= "Cancel: Exit program"
        $btnPress = Start-Diag-YesNoCan $diagMsg
        switch($btnPress){
            "Yes"{
                Remove-Item $pathSubDir -Recurse
                $dontPrint = New-Item -Path $pathSubDir -ItemType Directory
            }
            "No"{
                $tStamp = Get-Date -UFormat "%Y-%m-%dT%R"
                $fileRenamed = $pathSubDir.Split("\")[-1] + "_prior_"+ $tStamp.Replace(":","")
                Rename-Item -Path $pathSubDir -NewName $fileRenamed
                $dontPrint = New-Item -Path $pathSubDir -ItemType Directory
            }
            "Cancel"{
                Exit
            }
        }
    }
    $dontPrint = New-Item -Path $pathSubDir -ItemType Directory
    Write-Host "dontPrint: " $dontPrint

    # Create params
    $dirCurr = $PSScriptRoot
    $workingDir = $dirCurr +"\AmcacheParser\rla"
    $strArgs = "-d " +$path+ " --out " +$pathSubDir
    $params = @{
        Wait = $true
        PassThru = $true
        FilePath = "rla.exe" 
        WindowStyle = "Normal"
        ArgumentList = $strArgs
        WorkingDirectory = $workingDir 
    }

    $objProc = Start-Process @params

    # RLA.exe has a weird way creating the file structure for the, this simplifies it
    # Rename new "root" directory
    $dirToRename = get-childitem $pathSubDir
    Write-Host "DirToRename: " $dirToRename

    $dirNewName = $dirToRename.ToString()+ "_old"
    Rename-Item -Path $dirToRename.FullName -NewName $dirNewName

    # Find the root dir of the CyLR artifacts
    $dirCyLRRoot = Get-ChildItem -Recurse -Filter "C" $pathSubDir
    
    # Move CyLR root dir "C" up to where it should be
    Move-Item $dirCyLRRoot.FullName $pathSubDir

    # Delete the stub dir tree
    $dirToDelete = Get-ChildItem $pathSubDir -Filter "*_old*"
    Remove-Item $dirToDelete.FullName -Recurse
}

Function Followup-SQLECmd ($pathSrc, $pathFiles){
    $pathFilesSql = Get-ChildItem -Path $pathFiles -Filter "SQLECmd"

    # Loop through the files
    foreach ($file in Get-ChildItem -Path $pathFilesSql.FullName){

        # Get the file names for later use
        $fileOld = $file.FullName
        $fileNew = $file.FullName + ".new"

        # Read, make sure it has the column we want, and process the CSV
        $csv = Import-CSV -Path $fileOld
        $headers = ($csv | Get-Member -MemberType NoteProperty).Name
        $head = $headers -like "*Payload*"
        if ($head){
            # If the data in Payload is hex, convert it to ASCII, and replace in the CSV
            foreach ($line in $csv){
                $pload = $line.Payload
                if ($pload){
                    if ($pload.StartsWith("0x")){
                        $hex = $pload.Split("x")[1]
                        $clear = ($hex-split"(..)"|?{$_}|%{[char][convert]::ToInt16($_,16)})-join""
                        $line.Payload = $clear
                    }
                }

            }

        }

        # It was some crazy loop finding the individual files in each user account and running 
        # the full command on each one and renaming the output, or just analyze all the files at once and
        # get the username from the CSVs and add it to the file name
        
        # Get the path to the source file, not the output file
        # In the edge case that the artifact files (CyLR_hostname\C\Users\...) are located somewhere in the
        # current user's path (C:\Users\Analyst\...\CyLR_hostname\C\Users\..) we have to remove the path
        # above the artifacts so that we can find the victim username, not the analyst user name, but 
        # do it in such a way that it won't fail if there's only one "Users" in the path
        $fileSrc = $csv[0].SourceFile 
        $pathArtifacts = $fileSrc.ToString().SubString($pathSrc.length)

        # Break it into an array at the \'s
        $arrFileSrc = $pathArtifacts.split("\")

        # Step through the array to find the username
        $userName = ""
        $arrFileSrc | % {$ctr=0}{
            if ($arrFileSrc[$ctr] -Contains "Users"){
                $userName = $arrFileSrc[$ctr+1]
            }
            $ctr++
        }
        
        # If we caught a username insert it into the file name 
        $nameOld = $fileOld.split("\")[-1]       
        if ($userName){
            # Build the new file name 
            $nameNew = $nameOld.Insert($nameOld.IndexOf("_"), "_"+$userName)
        }else{
            $nameNew = $nameOld
        }

        # Write to a temp file, delete the original, rename temp file to original name
        $csv | Export-CSV -Path $fileNew -NoTypeInformation 
        Remove-Item -Path $fileOld
        Rename-Item -Path $fileNew -NewName $nameNew
    } 
}

<################>
<##### MAIN #####>
<################>

# Intro and quick cancel
$resIntro = Start-Diag-Intro
if ($resIntro -eq "Cancel") {exit}

# Set Source and Destination directories
$dirSrc = Start-Browswer-Folder("Please select the SOURCE directory. `nThe one where you see the 'C' folder in the CyLR artifacts:")
if ($dirSrc -eq "Cancel") {exit}

$dirDst = Start-Browswer-Folder("Please select the DESTINATION directory. `nThe one where the output will go:")
if ($dirDst -eq "Cancel") {exit}

# Get and display available tools
$objPwd = $PSScriptRoot
$strTools = Get-ChildItem $objPwd -Directory
Start-Diag-Tools($strTools)

<#
# Use defaults?
$diagMsg = "Accept defaults (where possible) and launch?"
$resDefaults = Start-Diag-YesNo($diagMsg)
#>

# Optionally clean all hives
$diagMsg = "Would you like to clean all dirty hives?"
$resRLA = Start-Diag-YesNo($diagMsg)
if ($resRLA -eq "Yes"){ 
    $rla = $true
    Write-Host "Src Directory: " $dirSrc
    Write-Host "Dst Directory: " $dirDst
    Tool-RLA $dirSrc $dirDst
}else { 
    $rla = $false 
}

# Start loop through tools
foreach ($t in $strTools){
    write-host $t
    if ($t -eq "rla"){ continue }

    $res = Tool-Gen $t $dirSrc $dirDst
    if ($res -eq "SKIP"){ continue }

    # Extraneous folloup actions
    switch($t){
        "SQLECmd"{
            Followup-SQLECmd $dirSrc $dirDst
        }
    }
}


