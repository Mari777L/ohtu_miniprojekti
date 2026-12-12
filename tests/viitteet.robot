*** Settings ***
Library           SeleniumLibrary
Library           OperatingSystem
Suite Setup       Open Browser    http://localhost:5000    headlesschrome
Suite Teardown    Close All Browsers

*** Test Cases ***
Etusivu latautuu
    Go To    http://localhost:5000
    Page Should Contain    Viitteiden hallinta
    Page Should Contain Element    name=citation_key

Uuden viitteen lisaaminen onnistuu
    Go To    http://localhost:5000
    Input Text    name=citation_key    Martin2008
    Input Text    name=author          Robert C. Martin
    Input Text    name=title           Clean Code
    Input Text    name=year            2008
    Select From List By Label    name=type    Kirja
    Click Button    Lisää viite
    Wait Until Page Contains    viite lisätty   timeout=3s

Lisatty viite nakyy viitelistalla
    Go To    http://localhost:5000
    Click Link    Näytä viitelista
    Page Should Contain    Martin2008
    Page Should Contain    Clean Code

Tyhja kentta estaa viitteen tallennuksen
    Go To    http://localhost:5000
    Input Text    name=citation_key    Martin2008
    Input Text    name=title           Clean Code
    Input Text    name=year            2026
    Select From List By Label    name=type    Kirja
    Click Button    Lisää viite
    Wait Until Page Contains    Kaikki kentät on täytettävä!    timeout=3s

Viitteiden suodatus toimii
    Go To    http://localhost:5000
    Input Text    name=citation_key    Virtanen2020
    Input Text    name=author          Maija Virtanen
    Input Text    name=title           Artikkelin otsikko
    Input Text    name=year            2020
    Select From List By Label    name=type    Artikkeli
    Click Button    Lisää viite
    Wait Until Page Contains    viite lisätty    timeout=3s

    Go To    http://localhost:5000
    Input Text    name=citation_key    Korhonen2022
    Input Text    name=author          Pekka Korhonen
    Input Text    name=title           Verkkosivun otsikko
    Input Text    name=year            2022
    Select From List By Label    name=type    Verkkosivu
    Click Button    Lisää viite
    Wait Until Page Contains    viite lisätty    timeout=3s

    Go To    http://localhost:5000/viitelista
    Element Should Be Visible    xpath=//h3[text()='Virtanen2020']
    Element Should Be Visible    xpath=//h3[text()='Korhonen2022']

    Input Text    id=vuosiSuodatus    2020
    Element Should Be Visible        xpath=//h3[text()='Virtanen2020']
    Element Should Not Be Visible    xpath=//h3[text()='Korhonen2022']

    Click Button    Tyhjennä suodatus
    Element Should Be Visible    xpath=//h3[text()='Korhonen2022']

    Input Text    id=kirjoittajaSuodatus    Korhonen
    Element Should Be Visible        xpath=//h3[text()='Korhonen2022']
    Element Should Not Be Visible    xpath=//h3[text()='Virtanen2020']

    Click Button    Tyhjennä suodatus
    Select From List By Label    id=type    Artikkeli
    Element Should Be Visible        xpath=//h3[text()='Virtanen2020']
    Element Should Not Be Visible    xpath=//h3[text()='Korhonen2022']

Viitteiden lataaminen onnistuu
    Remove Files    %{HOME}/Downloads/viitteet*.bib
    
    Go To    http://localhost:5000
    Input Text    name=citation_key    Martin2009
    Input Text    name=author          Robert C. Martin
    Input Text    name=title           Clean Code
    Input Text    name=year            2009
    Select From List By Label    name=type    Kirja
    Click Button    Lisää viite
    Wait Until Page Contains    viite lisätty   timeout=3s

    Go To    http://localhost:5000/viitelista
    Element Should Be Visible    xpath=//h3[text()='Martin2009']

    Click Element    xpath=//*[contains(text(), 'Lataa viitteet (.bib)')]
    Wait Until Created    %{HOME}/Downloads/viitteet.bib    timeout=5s
    ${sisalto}=    Get File    %{HOME}/Downloads/viitteet.bib
    Should Contain    ${sisalto}    Martin2009
    Remove File    %{HOME}/Downloads/viitteet.bib