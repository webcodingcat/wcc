# ARCHITECTURE: <project name>

<!-- What other components build on: components, interfaces and their
     meaning, data schema, formats, flows. How a component works inside
     (timeouts, step orders, retries, workarounds) goes into code comments.
     Every phase reads this file. -->

## Overview

<Three to five sentences: the components and how they work together.>

## Components

### <component>

- Purpose: <one line>
- Interface: <functions, endpoints or files, precise enough for parallel
  implementation>
- Depends on: <other components>

## Folders

<The top folders of the code, one line each with what belongs there, and
how a topic is divided inside once it grows. The number of files a folder
holds at most is `Folder limit:` in the project CLAUDE.md.>

## Extension to the target vision

For every item of the target vision in IDEA.md:

- <item>: <one or two sentences on how it is added without changing the core>

## Verified assumptions

- <assumption>: <result of the feasibility check>
