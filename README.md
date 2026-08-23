# EZ Launch
For a few years, I was on a dedicated incident responder.  The team I worked with used CyLR to collect client host artifacts and ran them through Eric Zimmerman's tools to generate timelines and artifacts.  Doing this by hand was tedious (and I didn't know about KAPE), so I decided to learn how to write PowerShell by writing a script to do this.  I mean, in bash or python that's like an easy hour or two, right?  How hard could it be in PS?  lol.

##  THIS VERSION DOES NOT WORK.  
I wrote it for .Net 4, but then the world moved on to .Net 6 and I rewrote parts for 6.  I could never get it to work in 6 because I'm not proficient in PS.  .Net 6 is now ancient so there's no point in updating this.

In order for this to work, you'll need:
- .Net 6
- A directory containing the "C" directory from the uncompressed CyLR dump
- A directory where you want the timelines and artifacts to be saved
- The EZ tools, and their associated files, as they appear in the image below
- (and you'll need to fix it, sorry)


 ![EZ Launch file tree](https://github.com/mbourn/EZ-Launch/blob/main/ezl-00.png)
