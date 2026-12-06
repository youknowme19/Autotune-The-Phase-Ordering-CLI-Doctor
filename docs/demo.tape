# VHS tape to record a 20-second Autotune terminal demo GIF:
#   brew install vhs && vhs docs/demo.tape
Output docs/images/demo.gif

Set FontSize 14
Set Width 1100
Set Height 640
Set Theme "Catppuccin Mocha"
Set Padding 20

Type "autotune doctor"
Enter
Sleep 2s

Type "autotune doctor examples/conv2d/kernel.c --preset quick --baseline -O0 --no-llm"
Enter
Sleep 14s
