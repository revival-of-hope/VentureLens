$v=New-Object -ComObject SAPI.SpVoice
$t=New-Object -ComObject SAPI.SpObjectToken
$id=(Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens' | Where-Object PSChildName -match 'YAOYAO').Name
$t.SetId($id)
$v.Voice=$t
$v.Voice.GetDescription()
New-Item -ItemType Directory -Force expressive | Out-Null
$i=0
foreach($s in ((Get-Content script.txt -Encoding UTF8) -split '\|')){
 $f=New-Object -ComObject SAPI.SpFileStream
 $f.Open((Join-Path $pwd ('expressive/{0:00}.wav' -f $i)),3,$false)
 $v.AudioOutputStream=$f
 $v.Rate=2
 $pitch=if($s.Contains('？')){3}elseif($i%4 -eq 0){2}else{1}
 $s=$s -replace 'VentureLens','Venture Lens' -replace 'GoSun','Go Sun'
 $s=$s -replace '^(我们|现在|那么|回到|接着|假设|以二零二五财年为例|只看今天)','<emph>$1</emph>'
 [void]$v.Speak(("<pitch absmiddle='$pitch'>"+$s+"</pitch>"),8)
 #$s -replace 'VentureLens','Venture Lens' -replace 'GoSun','Go Sun'))
 $f.Close()
 $i++
}


