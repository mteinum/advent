-- ADV-2B i Blender: bygger kortet med adv2b.py, rendrer det og viser bildene i Forhåndsvisning.
-- Bruk:  osascript blender/render.applescript [xx 00 01 10 11 jul] [--utkast] [--blender]
--   uten tilstander: velg i en liste
--   --utkast   800x500 og 32 samples, for å sjekke raskt
--   --blender  åpne scenen i Blender etterpå
-- Bildene, .blend-filene og loggene havner i blender/render/.

on run argv
	set here to do shell script "dirname " & quoted form of POSIX path of (path to me)
	-- Finder slår opp appen uten å starte den; Blender svarer ikke på AppleEvents
	tell application "Finder" to set blenderApp to POSIX path of (application file id "org.blenderfoundation.blender" as alias)
	set blenderBin to blenderApp & "Contents/MacOS/Blender"
	set states to {}
	set draft to false
	set openBlender to false
	repeat with a in argv
		set a to a as text
		if a is "--utkast" then
			set draft to true
		else if a is "--blender" then
			set openBlender to true
		else
			set end of states to a
		end if
	end repeat
	if states is {} then
		set picked to choose from list {"xx", "00", "01", "10", "11", "jul"} with title "ADV-2B" with prompt "Hvilke tilstander skal rendres?" default items {"11"} with multiple selections allowed
		if picked is false then return "Avbrutt."
		set states to picked
	end if

	set outDir to here & "/render"
	do shell script "mkdir -p " & quoted form of outDir
	set extra to ""
	if draft then set extra to " --samples 32 --res 800x500"
	set written to {}
	set lastBlend to ""
	repeat with tilst in states
		set tilst to tilst as text
		set base to outDir & "/adv2b-" & tilst
		display notification "Rendrer " & tilst & " …" with title "ADV-2B"
		try
			do shell script quoted form of blenderBin & " -b --factory-startup -P " & quoted form of (here & "/adv2b.py") & ¬
				" -- --state " & quoted form of tilst & " --out " & quoted form of (base & ".png") & ¬
				" --blend " & quoted form of (base & ".blend") & extra & ¬
				" > " & quoted form of (base & ".log") & " 2>&1"
		on error
			display dialog "Blender feilet på tilstand " & tilst & ". Se " & base & ".log" with title "ADV-2B" buttons {"OK"} default button 1 with icon caution
			return "Feil på " & tilst
		end try
		set end of written to POSIX file (base & ".png")
		set lastBlend to base & ".blend"
	end repeat

	display notification ((count of written) as text) & " bilde(r) i blender/render" with title "ADV-2B" sound name "Glass"
	set pngs to ""
	repeat with f in written
		set pngs to pngs & " " & quoted form of POSIX path of f
	end repeat
	do shell script "open -a Preview" & pngs
	if openBlender then do shell script "open -a " & quoted form of blenderApp & " " & quoted form of lastBlend
	return "Rendret " & (count of written) & " tilstand(er) til " & outDir
end run
