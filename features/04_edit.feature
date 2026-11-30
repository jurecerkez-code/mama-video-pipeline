@server
Feature: Hermes edits the video in the approved style and sends it
  Hermes follows skills/mama-video-auto/SKILL.md and uses the approved editor.
  Nobody approves the edit before it is sent (except in shadow mode), so every
  video passes the gate first: Hermes can only send through mamactl submit.

  Background:
    Given the server confirmed a package with clips and a script

  @block-3.1
  Scenario: One job at a time, prepared for Hermes
    Then the worker runs prepare, analyze and candidates
    And then starts Hermes with the mama profile and the mama-video-auto skill in the job folder
    And a second package waits in the queue until the first job is finished

  @block-2.1
  Scenario: Hermes edits without anyone typing
    Given the job folder has the transcript, the contact sheets and the smile candidates
    When the worker starts Hermes
    Then Hermes writes decision.json and config.json
    And Hermes looks at the cover frame and the preview frame before rendering
    And Hermes renders out.mp4
    And nobody answered a question during the edit

  @block-3.2
  Scenario: Hermes sends only through the gate
    Given Hermes finished the render
    When Hermes runs mamactl submit for the job
    Then the gate checks the decision, the frames and the measurements
    And only when every check passes the video is sent

  @block-3.2
  Scenario: The gate gives Hermes one second chance
    Given the gate finds text over her face
    Then Hermes gets the reason and edits again
    And when the second submit fails too the job is held

  @block-3.2
  Scenario: Hermes is stuck
    Given Hermes has not submitted the job after 60 minutes
    Then Hermes is stopped and the job is held with reason hermes_timeout

  @block-3.1
  Scenario: The server crashes in the middle of a job
    Given the job is in the edit stage
    When the worker is restarted
    Then Hermes starts the edit again and the transcription is not repeated

  @block-1.2 @block-3.2
  Scenario: The finished video has the approved look
    When the job is done
    Then the video is 1080x1920 at 30 fps
    And the first frame shows mom smiling at the camera with the hook title and the green subtitle
    And the hook fades out when her first sentence ends
    And captions show 1 to 3 words in white uppercase with the spoken word in green
    And the green banner with the title stays from the end of the intro to the end
    And the nutricentarzg.com card sits at the bottom from her closing sentence, never over her face
    And pauses are cut to about a quarter of a second except the natural pauses she keeps
    And she is never seen starting or stopping the camera
    And her voice is near -14 LUFS with light music under it that ducks while she talks
    And the video ends about one second after her last word with a short fade

  @block-1.3
  Scenario: Her Croatian is transcribed by the model that makes the fewest mistakes on her voice
    Given 3 golden videos with a transcript Jure corrected by hand
    When every candidate model transcribes them on the build machine
    Then the model with the lowest word error rate on her voice becomes the default
    And its word timings keep the captions in sync with her lips

  @block-3.2
  Scenario: No uncertain word reaches mom unchecked
    Given the transcription was unsure about a word that stays in the captions
    And neither her script nor a fix by Hermes confirms it
    When Hermes submits the video
    Then the gate sends it back to Hermes with that word
    And the video is sent only after Hermes fixed the word or confirmed it in context

  @block-2.2
  Scenario: The script decides the title and fixes misheard words
    Given her script contains a title
    When the job is done
    Then the hook and the banner show that title in uppercase, without parentheses
    And words the transcription misheard are corrected to what the script says
    And dialect words are written in standard Croatian

  @block-2.1
  Scenario: No script
    Given the script is empty
    When the job is done
    Then the title describes what the video shows, in natural spoken Croatian word order

  @block-3.2
  Scenario Outline: The job is held instead of sending a bad video
    Given <situation>
    Then the job is held with reason <reason>
    And in auto mode mom receives an email "Video malo kasni"
    And Jure gets a Telegram message with the job id and the reason

    Examples:
      | situation                                              | reason           |
      | more than 30 percent of the script is not in the video | script_coverage  |
      | no frame near the start where she smiles at the camera | cover_no_smile   |
      | text would cover her face or mouth                     | overlay_on_face  |
      | the camera recorded in 16:9 or in a flat colour mode   | stream_format    |

  @block-3.2
  Scenario: Sound and picture stay in sync
    When the job is done
    Then the lips and the voice are within one frame of each other
