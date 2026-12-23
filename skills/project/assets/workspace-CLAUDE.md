# Workspace

wcc workspace: this folder is no project and no repository. Each subfolder
with a `.project/` folder is a wcc project with its own repository, its own
planning documents and its own CLAUDE.md, whose rules hold inside it.

- `/wcc:project` here works across the projects: `wcc status` shows each
  of them, and a wish goes to the project it concerns.
- Nothing is planned or decided in this folder. `WORKSPACE.md` lists only
  what one project waits for from another.
- Work on a project happens in its folder, with `wcc --project <folder>`
  for the tool, and is committed in its repository.
- Talk to the user in the language they have configured or write in.
