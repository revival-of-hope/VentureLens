$v=New-Object -ComObject SAPI.SpVoice
$t=New-Object -ComObject SAPI.SpObjectToken
$id=(Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens' | Where-Object PSChildName -match 'YAOYAO').Name
$t.SetId($id)
$v.Voice=$t
$v.Voice.GetDescription()
New-Item -ItemType Directory -Force female | Out-Null
$i=0
foreach($s in ((Get-Content script.txt -Encoding UTF8) -split '\|')){
 $f=New-Object -ComObject SAPI.SpFileStream
 $f.Open((Join-Path $pwd ('female/{0:00}.wav' -f $i)),3,$false)
 $v.AudioOutputStream=$f
 $v.Rate=1
 [void]$v.Speak(($s -replace 'VentureLens','Venture Lens' -replace 'GoSun','Go Sun'))
 $f.Close()
 $i++
}

