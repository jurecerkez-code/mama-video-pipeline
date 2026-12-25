Feature: Mom changes a finished video in "Moji videi" in her app
  Her own app shows her videos; she pauses where something is wrong and says what (decision D23).

  @block-7.2 @client @server
  Scenario: Her finished videos are in the app she already uses
    Given the laptop has a device token and the server has two finished videos from it
    When mom presses "Moji videi" on the first screen or on her desktop
    Then she sees both videos with cover, date and "Gotov"
    And another laptop's videos are never listed

  @block-7.2 @client
  Scenario: The panel offers only what is on screen
    Given mom watches a video with a title, one graphic and the booking card
    When she pauses while the title is on screen
    Then she is offered "Naslov", "Titlovi", "Izreži ovu rečenicu" and "Zvuk"
    When she pauses on the booking card at the end
    Then she is offered "Kraj videa" and not "Naslov"

  @block-7.2 @client
  Scenario: What she typed counts without another button
    Given mom paused the video and wrote what she wants there
    When she plays on, moves to another second, goes back to the list or presses "Pošalji promjene"
    Then what she wrote is on her list of changes and she can take it away again

  @block-7.2 @server
  Scenario: A title and a music change come back in minutes without Hermes
    Given mom changed the title and pressed "Glazba je preglasna"
    When she sends the changes
    Then the worker makes only the final mix again, runs the gate and saves version 2
    And version 2 differs only in the title and the music level

  @block-7.2 @server
  Scenario: A cut goes to Hermes with its second and its words
    Given mom chose "Izreži ovu rečenicu" on a sentence and wrote a general note
    When she sends the changes
    Then one Hermes session gets the sentence, its source second and the note as "whole video"
    And code changes sent with it are already made

  @block-7.2 @server
  Scenario: Limits keep it safe
    Given three rounds of changes to the same video today
    When she sends a fourth
    Then she reads that she can send new ones tomorrow and nothing changes

  @block-7.2 @client @server
  Scenario: A version she does not like comes back in one press
    Given version 2 is the newest
    When she opens "Starije verzije" and presses "Vrati ovu" twice on version 1
    Then version 1 is saved as version 3 and mailed

  @block-7.2 @client
  Scenario: Readable in the evening
    Given Windows is in dark mode
    When the app opens
    Then it is soft dark, every text is at least 4.5:1 and the timeline zones 3:1
    And pressing the sun keeps it light from then on

  @block-7.2 @client @manual
  Scenario: On her laptop
    Given Tailscale is set up on mom's laptop and the server
    When mom opens "Moji videi" and changes the title of a finished video
    Then version 2 reaches Jure's mail and plays in "Moji videi"

  @block-7.2 @client @server
  Scenario: She sends, does something else, and the app calls her
    Given mom sent her clips and took the camera out
    When the video is finished on the server
    Then the app plays three rising notes and opens on "Video je gotov!"
    And while it was being made "Moji videi" showed which of four steps it is on

  @block-7.2 @client
  Scenario: The ready screen never interrupts
    Given mom is sending new clips when an older video becomes ready
    When the send is over and she closed the window
    Then the app opens on the finished video and the sound plays once

  @block-7.2 @client
  Scenario: Finished videos are in order on her disk
    When she presses "Preuzmi video" on a video and later on its version 2
    Then both are in one folder named by the date and the title
    And the parts of a series are in one folder with the name of the series

  @block-7.2 @server
  Scenario: In shadow mode Jure sees it first
    Given a finished video in shadow mode
    Then mom reads "Jure ga gleda" and cannot open it
    When Jure presses "Pusti mami"
    Then her app calls her as for any finished video

  @block-7.2 @client
  Scenario: Old raw clips leave her laptop by themselves
    Given the server confirmed her clips and she took the finished video 30 days ago
    Then the raw clips in Videos\Nutricentar are deleted
    And clips of a video she has not taken yet stay, and so do her texts and finished videos

  @block-7.2 @server
  Scenario: A sentence she cuts goes without Hermes
    Given a finished video in "Moji videi"
    When she pauses on a sentence and presses "Izreži ovu rečenicu"
    Then code takes that sentence out of the picture, the sound and the captions
    And the change is in the notebook of corrections
