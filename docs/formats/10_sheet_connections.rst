Sheets and connections files
============================

.. include:: /common.inc

This page is for people who build tools that draw or read a system's sheet. To
edit a sheet, see :doc:`/edit_connections`.

The stamp
---------

Every sheet drawn from a ``.chiplet`` carries a stamp,
``sheet-digest/1:<64 hex digits>``. It is a digest of what the file states for
the sheet. The same file gives the same stamp in every tool. KiCad holds it in
the title block's second comment, Xschem and Qucs-S in one text named
``chiplet_sheet_digest``. A sheet with two of these texts is refused
(``stamp_ambiguous``).

``packaging-flow edit --sheet`` compares the file with the state the sheet was
last read into, which it records in ``runs/.written/`` beside the file. For a
sheet never read before, it uses the stamp. If they differ, the sheet is
refused (exit 31), except one never read before that says the same as the file.

The record of a sheet folder
----------------------------

``sheet-export`` keeps a record outside the folder it writes: the folder's
path and the sha256 of each file. The records are in
``$XDG_STATE_HOME/chiplet-cosim/sheets``, or in
``~/.local/state/chiplet-cosim/sheets``. ``sheet-open`` and ``sheet-import``
compare the folder with its record, ``top.sch`` aside. An edited Xschem
``top.sch`` is also read as text first, and refused when it holds something
that Xschem could run.

The refusals are ``sheet_not_exported_here``, ``sheet_file_changed`` and
``sheet_unreadable``. A simulation that writes into the folder causes the
second one.

The connections file
--------------------

``connectivity.json`` has the format ``chiplet_system.connectivity`` with
``sheet: "classic"``. ``sheet-import`` writes version 1.4, or 1.5 when the
sheet shows a device. These keys under ``front_end`` say where it came from:

- ``tool`` and ``tool_version``: the program that read the sheet.
- ``sheet_digest``: the stamp, as it stands on the sheet.
- ``folder_trusted``: true when the sheet was read with ``--trust-folder``;
  otherwise the key is not there.

The file names the sheet's own files by relative paths, so keep both folders
where they are until the edit is written.

The commands' arguments and exits are in the image, in
``/opt/adk-tools/staging/chiplet-cosim/docs/commands.md`` and
``reference.md`` beside it.
