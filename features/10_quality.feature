Feature: Every video follows the approved recipe and is checked twice before it is sent
  The brand layers come from one approved kit, the gate looks at frames cut from the finished video
  with the editing model, and the code measures the whole video (decisions D17, D18, D21).

  @block-1.4 @server
  Scenario: Brand layers come from the approved kit
    Given the brand kit with the approved name tag, booking cards and outro
    When a video is rendered
    Then its name tag, booking card and outro are the approved files
    And the outro lasts 2 seconds after her last frame
    And a video whose name tag differs from the kit is refused by the gate

  @block-1.4 @manual
  Scenario: Mom approves the outro once
    Given the outro preview from the brand kit
    When Jure sends it to mom
    Then it goes into the kit only after her yes

  @block-1.5 @server
  Scenario: A text change does not render the whole video again
    Given a job that was rendered once
    When only the title changes
    Then the cuts, the zoom and the voice are reused
    And only the text and the final mix are made again
    And the picture is the same as a full render

  @block-2.2 @server
  Scenario: The finished video is judged on its own frames
    Given a rendered video whose booking card starts at 91.3 s
    When the gate looks at it
    Then the cover and the card are cut from out.mp4
    And the questions go to the editing model, at most 6 images

  @block-2.2 @server
  Scenario: A failed look goes back once with the frames, then the job is held
    Given a finished video whose last seconds show her walking out of the frame
    When the gate refuses it
    Then the repair session's task names the reason and the frames it was judged on
    And when the second video fails too, the job is held with a Croatian reason

  @block-2.3 @server
  Scenario: The whole video is measured against limits taken from approved videos
    Given the limits in assets/brand/quality.json
    When a finished video is measured
    Then quality.json lists format, size, loudness, sharpness, lip sync, cuts, safe zone, reading speed, first word, dead air, length and the time of the card and the outro
    And every value outside its limit is marked red with its number

  @block-2.3 @server
  Scenario: The mail needs both keys
    Given a video whose review.json approves every point
    And whose quality.json fails on loudness
    When the gate runs
    Then no mail is sent
    And Jure gets the quality card with the red line
