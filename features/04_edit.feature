@server
Feature: Hermes decides the edit in the approved style, code renders and sends it
  Hermes follows skills/mama-video-auto/SKILL.md and decides title, cuts and cover.
  The worker renders with the approved editor and runs the gate (decision D3).
  Nobody approves the edit before it is sent (except in shadow mode), so every
  video passes the gate first, and Hermes has no way to send anything.

  Background:
    Given the server confirmed a package with clips and a script

  @block-3.1
  Scenario: One job at a time, prepared for Hermes
    Then the worker runs prepare, analyze and candidates
    And then starts Hermes with the mama profile and the mama-video-auto skill in the job folder
    And Hermes gets no secret in its environment
    And a second package waits in the queue until the first job is finished

  @block-2.1
  Scenario: Hermes decides without anyone typing
    Given the job folder has the transcript, the contact sheets and the smile candidates
    When the worker starts Hermes
    Then Hermes writes decision.json and config.json
    And Hermes looks at the cover frame and the preview frame before it ends
    And Hermes neither renders nor sends
    And nobody answered a question during the edit

  @block-3.2
  Scenario: Only the gate sends
    Given Hermes finished its decision
    When the worker checks the decision, renders out.mp4 and runs the gate
    Then the gate checks the decision, frames it cut from out.mp4 and the measurements
    And only when every check passes the video is sent

  @block-3.2
  Scenario: The gate gives Hermes one second chance
    Given the gate finds text over her face
    Then a new Hermes session gets the reason and decides again
    And when the gate refuses the second attempt too the job is held

  @block-3.2
  Scenario: A wrong decision does not cost a render
    Given Hermes left an uncertain caption word unconfirmed
    When the worker checks the decision before the render
    Then the job goes back to Hermes without rendering

  @block-3.2
  Scenario: The vision model does not answer
    Given the vision model returns no valid answer three times
    Then the job waits and the gate asks again 10 minutes later
    And Hermes' second chance is not used up

  @block-3.2
  Scenario: Hermes is stuck
    Given Hermes has not finished its decision after 60 minutes
    Then Hermes is stopped and the job is held with reason hermes_timeout

  @block-3.1
  Scenario: Hermes ends without a result
    Given the Hermes session ended without sending and without holding the job
    Then the job is held with that reason
    And Jure gets a Telegram message with the job id and the reason

  @block-3.1
  Scenario: The gate refused once and Hermes stopped
    Given the gate refused the job once
    And the Hermes session ended without trying again
    Then the worker starts one new Hermes session with the gate's reasons

  @block-3.1
  Scenario: The server crashes in the middle of a job
    Given the job is in the edit stage
    When the worker is restarted
    Then Hermes starts the edit again and the transcription is not repeated

  @block-3.1
  Scenario: The worker stops during the transcription
    Given the job is in the analyze stage
    When the worker is restarted
    Then the transcription runs again and the clips are not joined again

  @block-3.1
  Scenario: A half written source is never used
    Given the worker stopped while it was joining the clips
    When the worker is restarted
    Then the clips are joined again from the start

  @block-1.2 @block-3.2
  Scenario: The finished video has the approved look
    When the job is done
    Then the video is 1080x1920 at 30 fps
    And the first frame shows mom smiling at the camera with the hook title and the green subtitle
    And the hook fades out when her first sentence ends
    And captions show 1 to 3 words in white uppercase with the spoken word in green
    And the green banner with the title stays from the end of the intro to the end
    And mom's name tag with her name and titles shows lower left for 5 s from the end of the intro, below the captions
    And the booking card for online consultations with nutricentarzg.com sits at the bottom from her closing sentence, never over her face or the food
    And pauses are cut to about a quarter of a second except the natural pauses she keeps
    And she is never seen starting or stopping the camera
    And her voice is near -14 LUFS with light music under it that ducks while she talks
    And the video ends just before she reaches for the camera, with a short fade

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
    When the worker checks the decision
    Then the gate sends it back to Hermes with that word
    And the video is sent only after Hermes fixed the word or confirmed it in context

  @block-3.2
  Scenario: The captions are what she says
    Given Hermes wrote a caption with a word she does not say, or left out one she does
    When the worker checks the decision before the render
    Then the gate sends it back to Hermes with what is on the screen and what she says
    And the video is not made until they agree or Hermes confirmed the words

  @block-3.2
  Scenario: Her sentences are neither cut nor sped up
    Given she speaks while she does work that is shown faster
    When the pieces of the video are put together
    Then the part in which she speaks plays at her own pace
    And a sentence that is in no piece goes back to Hermes once
    And when it stays out Jure reads it in the mail

  @block-3.2
  Scenario: The video ends when she has finished
    Given she says "Probamo malo", takes a bite and says how it is before she reaches for the camera
    When Hermes ends the video a second after "malo"
    Then the gate sends it back to Hermes with the second at which she reaches for the camera
    And the pause in which she eats is not shortened

  @block-2.4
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
