# Asset-to-needs operating programme

## Purpose

Identify the attribution, access and maintenance of independent scripts, tests, project files and external documents.

## Scope

The table path corresponds to the target project root directory. First, you find the equivalent of the project's actual command, reader and available information. When you use the ResearchHarness layout, select the location of the new file according to the following table. The subdirectories are enabled with the actual use of the scene.

## Attribution of files

| Location | When to use | Responsible for content and physical access |
| --- | --- | --- |
| `scripts/<purpose>/` | There are batches, sorting, aggregations or exportes that can be initiated independently | Saves the operator's entry and the description you want. Scripts are called through an open interface to a task, a result reader or other official accomplishment. Use instructions to give a running directory, parameters and output. |
| `scripts/examples/` | There are stand-alone demonstrations | Saves the presentation portal. Shared computing and reading and writing continue to be provided accordingly. |
| `tests/test_<behavior>.py`、`tests/product/` | Public behaviour with ongoing maintenance or return subject to review | A small number of examples can be placed directly at `tests/`. A group of products is placed at `tests/product/` as agreed by the project. |
| `tests/integration/` | Need to check cross-module, physical service or operating environment interface | Maintenance of examples of access links, with an indication of operating conditions, resource requirements and coverage. |
| `tests/fixtures/` | Multi-group testing for shared fixed input or expected results | Saves small samples, sources and fields that need to be distinguished. |
| Root Directory `README.md`,`doc/datasets.md`,`doc/models.md`,`doc/tasks.md` | Researchers need to check components, formulations, parameters and mission products | README provides access and navigation. Three components describe data sets, models, tasks and various shared parameters, respectively. The same document is filled in physical position and points to it from README. |
| `doc/code/`、`doc/code/development/` | Structures, interfaces and maintenance methods that require long-term access | The former describes the transfer of components and the coding function, while the latter presents examples of development processes and extensions. |
| `doc/knowledge/`、`doc/environment/` | Research knowledge or operational environment statement with ongoing maintenance | The test results follow the corresponding run records. |
| `third_party/<upstream-name>/` | Normal use requires keeping external source code or information with the project | Saves an official copy, corresponding version, licence and local change description. Reliance on a declaration or official call point to the version that is actually used. The project has its own fit-for-use module. |
| `experiment/<matching-run-directory>/` | When the experiment or its analysis script produces information on the corresponding operation | Keeps the configuration, log, report, weight and provisional calculator of the operation. Formally indicates the location of the reference record. |

GitHub releases configurations that are placed according to the maintenance mode selected for the project. The project is self-published using the root directory `.github/`, and online maintenance is defaulted to prepare and execute the release from within your skills by `maintain-github`.

## Building sustainability from real needs

- **Validation of use before creation.** The independent script is based on operations that have occurred or are clearly to be performed. Tests start from actual malfunctions, public engagements, or the expectations of existing users. External documents start from what is actually required by the project or from information..
- **Factual selection of the current project.** Use the existing language, operating environment, tools, and entry points. Under the current mandate, checks are carried out to record unverified matters of actual command, outcome location and impact judgement..
- **Bring the active part to the daily use..** If you have a continuing use, you will enter the entry, maintenance location and description that is actually in use in the project. `results/<run ID>/`.Upon completion of one-time clean-up, preserve evidence for actual use and dispose of temporary material as authorized.
- **Connect functional review as required.** `maintain-code` This applies to the review of assigned source codes and directories to form a determination of retention, access, replacement or removal by means of physical use, call relationships and core functional checks. Tests are the closest part of the interface. The review determines the real scenes and determinations, and the skills make the checks available, operate and access the formal tests by value. Independent scripts and external source codes are the subject of direct review, the skills are the entry, call and asset maintenance..

## Deliver project files

1. Confirm the root of the project that owns the file. If an existing file meets the request, link directly to it using its absolute project path. A request for a download link authorizes sharing the existing file.
2. For a new export, delivery copy, or download bundle, use the responsible `scripts/` directory if the project layout accepts the file type there. Otherwise use the relevant `assets/` folder. Apply this to bundles assembled from existing run files, including when every file comes from the same run. Reserve the experiment's reports and artifacts folders for files written by the run itself. Keep existing originals in place.
3. Resolve the destination and its parent directories before creating folders, writing, copying, or running an exporter. Use a location whose resolved path is inside the project root, including when an output path goes through a symbolic link. Use a location outside the project only when the user explicitly requests it. A request to make a file downloadable leaves the project destination in effect.
4. When a delivery creates a new asset group, add its `README.md` with the contents and source files. Before replying, verify that each absolute link opens the requested file at the checked path.

## Independent Script

The typical duties include batch collation, cross-result aggregation, export and manual operations.

1. ** Generates. ** Pushes back from the operation to be performed by the user and from the document or result to be obtained. Finds the actual input and current manual steps, checking that commands, scripts and official reading interfaces are in place. Determines which calculations or readings are required for scripts, and which calculations or writings can be used directly. Write first the smallest entry to complete the current operation.
2. ** Processes. ** Clarify the running position, input range, parameter, output location, and duplicated behavior. Identify the valid input, missing items, and partial results in the way that the project already exists, so that the user can see what is being processed. Use the stand-alone output position to try and run with the current authorization when covering. Repeated scripts use the current name and place of the item.
3. When ** Executes and validates. ** is approved, the exit status is checked, the file is generated, and the range, fields and values on which the user does rely. Where there are missing items that affect the use or repeat the performance, the selection is confirmed by the actual encountered or agreed conditions. The success criterion is based on the user's ability to obtain and continue using the delivery.
4. ** Use and update itself. ** provides the operational command, environment, input source and result location at the location that the operator actually looks at. When you change a script, confirm which parameters and outputs are used from the existing call point. Update these calls, read and describe when the interface of the real user changes. Whether or not to continue independent, access or remove depends on the functional value, use `maintain-code` to review the actual operation and delivery.
5. **Update Item.** When there is a continuous manual use, the script is delivered to the normal manual entry point of the project. The stable calculation used by multiple portals enters the responsible achievement, through which the script continues to operate. When it becomes part of a formal scientific mission, the normal distribution, configuration and results of the mission are readable..

When you remove a script, check the README, the time job, the workflow and the direct caller. When the script is incorporated into the public entry point, update the call and migration instructions. Remove the original script, the exclusive configuration and the example by range and record the reading position of the old product.

## Testing and sharing of test information

The agreement used to record and protect a genuine act also provides repetitious evidence for comparing the candidate changes.

1. ** Generates. ** from the actual failure, the public entry point agreement or the known caller requires that the inspected act be determined. Check the actual responsible module and the available test entry, and write down the current observation, the correct result and its source. When the function is judged, use `maintain-code` to select the actual scene that distinguishes the outcome from the previous one.
2. **Process.** Reuse existing examples, inspection tools and sample preparation methods. The minimum entry is to maintain the conditions for triggering a malfunction or determining the outcome, and to assert the visible behaviour of the focus caller..
3. When approved, ** executes and validates. ** starts with the minimum use of the project's entry. For failure repair, it confirms that the expected failure is observed prior to repair, corrects the actual responsibility module and confirms it with the same check. New behaviour confirms the intended result with the real use access. If necessary, run the affected next-door inspection. Distinguishing between the assertion of failure and the failure of the interpreter, dependence, data, etc.
4. Use ** for self-updating. ** indicates how and under what conditions the project operates at the existing check entrance. When maintaining the old example, ascertain from its protected behaviour why adjustments are required.
5. ** Update Project. ** Temporary use with long-term non-regressive value is transferred to a formal test and is performed by the existing test group or workflow of the project.

When you remove a test, indicate whether the corresponding act has been cancelled, covered by an existing example, or why the value of the permanent check has been lost. Synchronize the test entry and workflow. Share the sample with the remaining example and process the exclusive sample with the permission.

## Item documents

The contents can be saved close to the code, configuration, or result, and stand-alone documents serve the actual reader who needs to be consulted.

1. **Generate.** First, it is clear whether the reader needs to work, complete the operation, search the parameters, or understand the rationale. Check the documents and factual sources, follow the generic name of the code, project, and discipline, and choose to supplement the existing chapter or establish an independent statement..
2. **Process.** The project is based on the current entry, configuration and product. The findings are based on the actual run records and results. The chart shows the current chart, the generation process and the statistical scope. Distinguishing the actual observations, explanations and areas to be confirmed..
3. **Authentication.** Check links, commands, prefixes and output locations according to the intended order of use of the reader. When an authorization is actually executed, the steps required to move through the user and view the delivery are described. The rest are checked article by article using the current interface, existing products and records to indicate the key elements that remain to run..
4. ** Use and update itself. ** Finds the document from the reader's available navigation, instructions or delivery portal. The update identifies the affected statements, examples and delivery packages along with all actual references.
5. ** Update Project. ** Documenting work identifies the person responsible for and the user, repairs the corresponding capacity as mandated or updates the identified agreement. Sync files after the entry or product changes to ensure that the next reader can complete the work along the new path.

When you remove or merge a document, look first at references in README, other documents, public deliveries and codes. The current contents are placed on the new responsible page and are synchronized with the navigation, and the historical calibre is kept with the original running record.

### Project document index and component description

From README Enter `doc/README.md`,Maps each physical level one directory. When the project uses the project protocol, the fixed access and format of the data set, model, task, parameter, experiment, knowledge, environmental and source structure is maintained in accordance with its project file specifications..

- **Shared Parameters.** Confirms the parameter name, meaning, unit and position from the actual configuration, interface and call code shared by each component. Multiple components share one parameter but the default value is different, indicating the common syntax, the source of the default value for the reference parameter page, and the actual difference in the corresponding subsection. When the configuration is overwritten by the formula, command line or check point, indicate the priority relationship..
- ** For each entry. ** Writes the main function and use scene, selection or public entry point, main input and output, as well as the meaning, conditions of application and default values that need to be known for key parameters. Link the name of the component to actual realization or formulation. The data set highlights the source, division and sample, the model highlights the input output, variant and weight, and the task highlights the grouping, calculation or indicator and the location of the result.
- The ** check access and parameters. ** data sets start with the reading or preparation portal and data configuration of `datasets/`. The model starts with a series of statements, build and weight loads in `models/`. The task starts with the `tasks/` official interface, selected formulation, run distribution and result reading. Write whether a name is a command parameter, configuration key, or achieves an internal constant. Default values are based on the actual default entry and are shown separately when there is a formula difference.
- ** Maintenance changes. ** Checks the description along the default configuration, real formulation and parameter reading. Synchronize the entries, common description and navigation when adding or deleting components, default changes, indicator changes or results move. The historical results are explained in the current configuration.

## External documentation for inclusion in projects

The responsibility for independent maintenance includes source, version, local modification and updating. The form of introduction is determined on the basis of actual callability, replicability and the project’s existing dependency mechanisms.

1. **Generate.** Only if continuous use actually requires the project to keep external documents with the project..
2. ** Processes. ** experimental copies keep their correspondence with the original source, recording the location, version or submission, applicable licence and local change. Validation values are to be recorded when the exact document version is identified. The project ' s own conversion or adaptation is to be placed in the project ' s implementation. The external copy is to be retained for the reasons for which the changes were made and the scope of the document.
3. When ** executes and validates. ** is approved, a representative input is entered from the real entry of the project to validate the call, including the required operating environment, the actual version read and the results given downstream.
4. ** is used to update itself. ** is used to read or adapt from existing project dependencies. The update looks at the actual caller and saved version of the results, compares the upstream changes with the local adaptation, and processes changes in the interface, configuration, output or version. `maintain-code` is used to assess the actual contribution and impact.
5. The ** project is updated. **, after a trial has proved to be a continuing need, formally points to a retroactive version, synchronizes the configuration, environment, description, and core checks required for the project. There are still historical results in using the old version, keeping the current source records.

When you remove an external copy, check the import, build, package content, document link and historical version references. Adjust the alternative dependencies needed for the official call, and keep the original source and version to which the historical run can be pointed when you remove the exclusive fit and record.

## Points for reference items

The `tests/test_workflow.py` of the CUB template covers the operational link, `tests/test_boundaries.py` checks the functional boundary, with examples of project maintenance at `doc/code/development/engineering.md`. nanoGPT collates copies from README to `doc/datasets.md`, `doc/models.md` and `doc/tasks.md`, with parameters for data preparation, model realization and reconciliation with the `conf/` formulation. Its `bench.py` is an independent script entry point where the script maintenance step applies.
