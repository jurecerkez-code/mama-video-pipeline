Feature: Jure corrects a video on its timeline and gets the next version
  Every video that passed the gate is kept as a version. Jure watches it on the review page,
  pins what is wrong to a second, and Hermes repairs only those places (decision D16).

  @block-2.4 @server
  Scenario: Every passed video is kept as a version
    Given a job whose video passed the gate
    When the gate passes it again with a new render
    Then the job has versions v1 and v2
    And version v1 still holds its own video and the timeline that made it

  @block-2.4 @server
  Scenario: A correction reaches Hermes in source seconds
    Given version v1 of a job where second 10.5 of the video comes from second 15.5 of the source
    When Jure pins the comment "makni ovaj dio" to second 10.5 and asks for the next version
    Then the job waits for a new Hermes session
    And the task for that session lists the correction at source second 15.50 with the words spoken there
    And the task tells Hermes to change only what the corrections ask

  @block-2.4 @server
  Scenario: The review page opens only through a link that was handed out
    Given the review page runs in the inbox
    Then a request without a login is refused
    And a device token from the upload app is refused
    And a one time link from mamactl review-link works once
    And the link in the mail works for thirty days and can be opened more than once, so mom can use it from her phone

  @block-3.4 @server
  Scenario: Jure decides about a video the checks stopped
    Given a job that is held with a finished video
    When Jure opens the link in the message about it
    Then he reads the reason and watches the video, and mom sees none of it
    And "Dobar je, pošalji mami" gives it to mom, in her program and by mail
    And a comment with "Napravi novu verziju" sends it back to Hermes with that comment
