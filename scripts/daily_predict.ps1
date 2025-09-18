Param( [string]$Date = "today" )
python -m app.cli.main orchestrate --mode overnight --date $Date
python -m app.cli.main orchestrate --mode nightly --date $Date
