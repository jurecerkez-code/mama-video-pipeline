Feature: Every video follows the approved recipe and is checked twice before it is sent
  The brand layers come from one approved kit, Hermes checks the finished video with stills,
  and the code measures the whole video. The mail goes only when both agree (decisions D17, D18).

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
  Scenario: Hermes decides in one session and checks the finished video in another
    Given a received job
    When the worker runs it
    Then session A writes decision.json and config.json and ends
    And the worker renders out.mp4 and cuts the stills from it
    And session B writes review.json with a verdict and a still for every point of the checklist

  @block-2.2 @server
  Scenario: A failed check goes back once, then the job is held
    Given a finished video whose last second shows her reaching for the camera
    When session B checks it
    Then the job goes back to session A once with the reason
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
