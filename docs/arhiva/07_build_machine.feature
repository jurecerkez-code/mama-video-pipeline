Feature: The build machine and the accounts are ready before any code is written
  Module M1 starts here. Everything in this file happens in Berlin on
  Jure's Windows laptop and his accounts, before the first line of
  pipeline code.

  @manual @block-0.1
  Scenario: Every account the pipeline needs works
    Given Jure created the sender Gmail, the Telegram bot and his Nebius key
    When he sends a test mail from the sender account and a message to the bot
    Then the mail arrives and the bot answers
    And the tool calling model and the vision model he chose are both in Nebius' model list
    And every value is in the .env on his laptop and nowhere in git

  @manual @block-0.2
  Scenario: The build machine and the golden set are ready
    Given Python, ffmpeg, Git and the GitHub CLI are installed on Windows
    When Jure runs hermes chat --oneshot -q "hello" and python tools/next.py
    Then Hermes answers and the next block is printed
    And the golden set holds 3 single videos, the no script video and the series, each with RAW, script and final

  @server @block-1.1
  Scenario: The editor runs on Windows with nothing installed by hand
    Given the editor's Python environment and the fonts from server/editor/fonts
    When analyze runs on golden video 1
    Then the transcript and both contact sheets exist
    And no font had to be installed on Windows
