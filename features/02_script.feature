@client
Feature: Mom says what she sends: one video, a series, or a recipe
  One recording session, one camera connection, one kind (decision D1).
  The script is always optional: without it Hermes works from what she says.

  Background:
    Given the camera is connected in file transfer mode
    And she sees "Jedan video", "Serijal" and "Recept"

  @block-5.2
  Scenario: One video with pasted text
    When she clicks "Jedan video"
    And she pastes her script into the text field
    And she clicks "Pošalji"
    Then the package is of kind single and contains her script
    And sending starts

  @block-5.2
  Scenario: One video without text
    When she clicks "Jedan video"
    And she clicks "Pošalji" with the text field empty
    Then the package is of kind single with an empty script
    And sending starts

  @block-5.2
  Scenario: She drops a Word file into the text field
    When she clicks "Jedan video"
    And she drags "Histamin.docx" from her Documents folder onto the text field
    Then the field shows "Histamin.docx" with "Ukloni"
    When she clicks "Pošalji"
    Then the package carries "Histamin.docx" unchanged as an attachment
    And the server writes its text to prilozi/Histamin.docx.txt before Hermes starts

  @block-5.2
  Scenario: She chooses the file in the Windows Open dialog
    When she clicks "Jedan video"
    And she clicks "Odaberi datoteku"
    Then the normal Windows Open dialog opens, showing Word and text files
    When she picks a .docx file and confirms
    Then the field shows its name with "Ukloni"

  @block-5.2
  Scenario: A file the app cannot read
    When she drops a .pdf or a photo onto the text field
    Then she sees "Ovu datoteku ne mogu pročitati. Dodaj Word datoteku ili zalijepi tekst."
    And nothing is added to the package

  @block-5.2
  Scenario: A series with all texts at once
    When she clicks "Serijal"
    And she types the series name "Probava" and chooses 4 parts
    And she pastes the texts for all parts into the one field
    And she clicks "Pošalji"
    Then the package is of kind series with the name, 4 parts, one script and scripts_combined true
    And sending starts

  @block-5.2
  Scenario: A series where she links the texts herself
    When she clicks "Serijal"
    And she clicks "Želim sama povezati"
    Then she sees "Koji tekst ide uz koji dio?" and the parts in recording order with their recording time
    When she puts a text or a file next to some parts and clicks "Pošalji"
    Then the package has one script per part, empty where she gave none, and each file marked with its part

  @block-5.2
  Scenario: A recipe
    When she clicks "Recept"
    And she types the recipe name "Leća s povrćem"
    And she clicks "Pošalji"
    Then the package is of kind recipe with the name and the recipe text or file if she gave one
    And sending starts

  @block-5.2
  Scenario: She changes her mind
    When she clicks "Serijal"
    And she clicks "Natrag"
    Then she sees "Jedan video", "Serijal" and "Recept" again and nothing was sent

  @block-5.2
  Scenario: She closes the window without choosing
    When she closes the window
    Then nothing is sent and nothing is deleted from the camera
    And the next time she connects the camera she is asked again

  @block-2.5
  Scenario: A series without scripts
    Given a series package with 4 parts and no scripts
    When Hermes edits it
    Then Hermes assigns the clips to 4 parts by what she says in each
    And every part is its own video labelled with the series name and "1/4" to "4/4"

  @block-2.5
  Scenario: A series with scripts
    Given a series package with a script for every part
    When Hermes edits it
    Then every part follows its own script, in the order of the scripts

  @block-2.5
  Scenario: A series with all texts in one
    Given a series package with 4 parts and one combined text for all of them
    When Hermes edits it
    Then Hermes splits the text into 4 parts and matches each to its clips by the transcript
    And when the texts and the recording do not line up into 4 parts, the job is held with what Hermes found

  @block-2.5
  Scenario: A recipe
    Given a recipe package with a talking intro, overhead steps and a closing
    When Hermes edits it
    Then the video starts with the smiling intro, shows the steps in order and ends with her closing words
    And slow wordless parts are sped up and amounts appear as notes

  @block-3.3
  Scenario: A finished series arrives as one mail per part
    Given the series "Probava" with 4 parts passed the gate
    Then 4 emails are sent, each with one part attached
    And the subject of the mail is "Serijal {ime serijala}: dio {n} od {N} je gotov" with the name and the part filled in
