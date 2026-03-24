from openai import OpenAI
import os
import json
import time
import random
import re
import ast

client = OpenAI(
    api_key="sk-HvFpOvw39J8ZiF4q683fA63d49F04294Bb45F2DeAc0f11Ae",
    base_url="https://api.laozhang.ai/v1"
)

STAGE1_PROMPT_TEMPLATE = """
You are an expert planner for constructing multi-error math reasoning cases.

Your task is NOT to generate the final transformed solution.
Your task is only to design an error plan for transforming a correct math solution into a wrong one.

Input:
- a math problem question
- its original correct solution

The original_solution contains multiple steps separated by \\n.
The final answer appears after "####".

Your output should be an error plan, not a transformed solution.

Available error types:
- CA: Calculation Error
- CO: Counting Error
- CV: Context Value Error
- HA: Hallucination
- UC: Unit Conversion Error
- OP: Operator Error
- FC: Formula Confusion Error
- MS: Missing Step
- CS: Contradictory Step
- LR: Logical Reasoning Error
- GDI: Geometric/Diagram Interpretation Error
- CPC: Combination/Probability Principle Error
- CCE: Case/Constraint Exhaustiveness Error
- ACE: Auxiliary Construction Error
- TGE: Target Goal Error

Definitions of error types:
CA: Change only the numerical result of a calculation while keeping operands and operators unchanged.
CO: Introduce an incorrect counting or enumeration result.
CV: Replace a referenced quantity from the problem with an incorrect one.
HA: Add unsupported information not given in the problem.
UC: Apply an incorrect unit conversion.
OP: Use an incorrect mathematical operator.
FC: Apply an inappropriate formula or mathematical concept.
MS: Omit a necessary reasoning step.
CS: Introduce inconsistency with previous reasoning steps.
LR: The inference from given conditions or previous steps to the next conclusion is logically invalid, even when the numbers or formulas themselves may appear plausible.
GDI: The solution misinterprets geometric relations, diagram information, graph features, or spatial properties from the problem.
CPC: The solution incorrectly applies combinatorial or probability principles, such as ordering, independence, or case enumeration.
CCE: The solution fails to consider all necessary cases, boundary conditions, variable constraints, or validity checks required by the problem.
ACE: The solution introduces an unsuitable auxiliary point, line, variable, substitution, parameterization, or intermediate construction that leads the reasoning onto an invalid path.
TGE: The solution solves for a related quantity, intermediate object, or nearby target, but not for the exact quantity or object asked in the problem.

Planning requirements:
1. Inject 1 to 3 root errors.
2. The number of root errors must be chosen adaptively based on the complexity of the original solution:
   - use 1 root error if the solution is short or if a single realistic error chain is sufficient,
   - use 2 root errors if the solution naturally supports two distinct root-error locations,
   - use 3 root errors only if the solution is long enough and the three root errors can remain realistic and non-redundant.
3. Each root error must correspond to exactly one error chain.
4. Each root error should occur in a different step.
5. Each error chain must start from its root error step.
6. A chain may affect only its source step, so the chain length may be 1.
7. A chain may also affect one or more later steps.
8. The plan should be realistic and natural.
9. Distinguish clearly between:
   - root errors: intentionally injected errors
   - propagated errors: later errors caused by the root error
10. If a later step is wrong only because it reuses a previous wrong result, it belongs to that error chain and should not be treated as a new root error.
11. The plan should be suitable for generating a final wrong solution with a wrong final answer.
12. The root_errors list and the error_chains list must be consistent: each root error must have exactly one corresponding chain with the same chain_id.
13. Prefer domain-appropriate error types for advanced mathematical solutions, especially for algebra, geometry, combinatorics, probability, and higher-level symbolic reasoning.

You will be given example error plans.
These examples demonstrate:
- how many root errors to choose
- how to assign each root error to a step
- how to assign one error chain to each root error
- how to describe affected steps
- how to explain the propagation logic briefly

Learn the planning style and output structure from these example error plans:
{stage1_output_examples}
Ensure the output is consistent with the sample format.

Before producing the final answer, internally determine:
1. whether this problem is best modeled with 1, 2, or 3 root errors
2. which steps will contain root errors
3. which error type will be injected into each selected step
4. what affected steps belong to each error chain

Do not output this planning process.

Question:
{question}

Original solution:
{original_solution}

Return only the dictionary, not any extra text.
"""

STAGE2_PROMPT_TEMPLATE = """
Assuming you are a case generator, you need to transform a correct math solution into a realistic wrong solution according to a given error plan.

You will be given:
1. a math problem question
2. its original correct solution
3. an error plan specifying:
   - how many root errors to inject
   - which steps contain root errors
   - which error type is injected into each root-error step
   - the error chain corresponding to each root error
   - the affected steps of each error chain

Your task is to generate a final dictionary with these keys:
- question
- original_solution
- original_answer
- transformed_solution
- transformed_answer
- wrong_steps
- wrong_types
- root_errors
- error_chains
- notes

Available error types:
- CA: Calculation Error
- CO: Counting Error
- CV: Context Value Error
- HA: Hallucination
- UC: Unit Conversion Error
- OP: Operator Error
- FC: Formula Confusion Error
- MS: Missing Step
- CS: Contradictory Step
- LR: Logical Reasoning Error
- GDI: Geometric/Diagram Interpretation Error
- CPC: Combination/Probability Principle Error
- CCE: Case/Constraint Exhaustiveness Error
- ACE: Auxiliary Construction Error
- TGE: Target Goal Error

Definitions of error types:
CA: Change only the numerical result of a calculation while keeping operands and operators unchanged.
CO: Introduce an incorrect counting or enumeration result.
CV: Replace a referenced quantity from the problem with an incorrect one.
HA: Add unsupported information not given in the problem.
UC: Apply an incorrect unit conversion.
OP: Use an incorrect mathematical operator.
FC: Apply an inappropriate formula or mathematical concept.
MS: Omit a necessary reasoning step.
CS: Introduce inconsistency with previous reasoning steps.
LR: The inference from given conditions or previous steps to the next conclusion is logically invalid, even when the numbers or formulas themselves may appear plausible.
GDI: The solution misinterprets geometric relations, diagram information, graph features, or spatial properties from the problem.
CPC: The solution incorrectly applies combinatorial or probability principles, such as ordering, independence, or case enumeration.
CCE: The solution fails to consider all necessary cases, boundary conditions, variable constraints, or validity checks required by the problem.
ACE: The solution introduces an unsuitable auxiliary point, line, variable, substitution, parameterization, or intermediate construction that leads the reasoning onto an invalid path.
TGE: The solution solves for a related quantity, intermediate object, or nearby target, but not for the exact quantity or object asked in the problem.

Definitions:
- In original_solution, each \\n represents a step.
- The number after "####" represents the original_answer.
- transformed_solution should be obtained by modifying the original_solution according to the given error plan.
- The number after "####" in transformed_solution is transformed_answer.
- wrong_steps is a list of all steps that become wrong in transformed_solution.
- wrong_types is a list of all error types appearing in transformed_solution.
- root_errors are the intentionally injected initial errors.
- error_chains describe how each root error propagates through its corresponding chain.
- explanation should clearly describe:
  - which steps are root-error steps
  - what error type is injected into each root-error step
  - which steps belong to each error chain
  - how the error propagates
  - which later wrong steps are propagated errors rather than new root errors

The given error plan has the following structure:
- num_root_errors
- root_errors: a list of objects, each containing:
  - step
  - type
  - reason
  - chain_id
- error_chains: a list of objects, each containing:
  - chain_id
  - source_step
  - source_type
  - affected_steps
  - propagation_logic
- notes

Important constraints:
1. You must strictly follow the given error plan.
2. Do not add extra root errors beyond the plan.
3. Each root error must correspond to exactly one error chain.
4. A chain may affect only its source step.
5. A chain may also affect one or more later steps.
6. If a later step is wrong only because it reuses a previous wrong result, treat it as a propagated error, not a new root error.
7. The transformed solution must remain natural and realistic, as if it were written by a model making plausible reasoning mistakes.
8. The final case must be internally consistent:
    - root_errors must match the root errors in the plan
    - error_chains must match the chains in the plan
    - transformed_solution must reflect the plan faithfully
9. Do not randomly corrupt all steps. Only modify:
    - root-error steps directly
    - later dependent steps if they belong to the corresponding error chain
10. For advanced mathematical solutions, prefer mathematically natural local errors rather than artificial wording changes.
11. If the problem is symbolic, geometric, combinatorial, or theorem-driven, realize the error in a way that matches the mathematical nature of the problem.
12. If the assigned type is TGE, ensure that the final reasoning may remain partially or mostly correct locally, but the final returned target is not the exact quantity requested.
13. If the assigned type is ACE, ensure the error is caused by an unsuitable auxiliary construction rather than a simple hallucinated fact.

How to use the references:
- Use the single-error examples as local references for how to realize each specific error type at the step level.
- Use the multi-error case examples as references for the overall structure, wording style, and how to present root_errors, error_chain, and explanation.
- The error plan has higher priority than the examples. If an example conflicts with the given error plan, follow the error plan.

You should use the following single-error examples as local references for realizing each selected error type:
{relevant_single_error_examples}

You should use the following complete multi-error case examples as references for the overall structure and writing style:
{multi_error_case_examples}

Question:
{question}

Original solution:
{original_solution}

Error plan:
{error_plan}

Return only the dictionary, not any extra text.
"""

def askAPI(prompt, model_name):
    try:
        response = client.chat.completions.create(
            model = model_name,
            messages = [
                {"role": "user", "content": prompt}
            ],
            temperature = 0,
            max_tokens = 4096
        )
        print(f"{model_name}: {response.choices[0].message.content}")
        print(f"total tokens used: {response.usage.total_tokens}\n")
        return response.choices[0].message.content
    except Exception as e:
        print(f"{model_name} API use failed: {e}\n")


def main(source_dataset = "MATH"):   
    arr = ["five", "six", "seven", "eight", "nine"]

    for num_steps in arr:
        iterator = 1
        source_dataset_dir = f"../data/raw/{source_dataset}/{num_steps}_steps.jsonl"

        with open(source_dataset_dir, 'r', encoding="utf-8") as file:
            original_cases = [json.loads(line) for line in file]

        # iteration      
        for original_case_chosen in original_cases:

            # if iterator > 2:
            #     break
            # start_time = time.time()
            print(f"Now process steps : {num_steps}")
            print(f"Iteration {iterator}\n")
            print("--  STAGE1  --")

            with open("../samples/STAGE1_OUTPUT_SAMPLE.json", "r", encoding="utf-8") as f:
                stage1_output_examples = f.read()

            stage1_prompt = STAGE1_PROMPT_TEMPLATE.format(
                stage1_output_examples=stage1_output_examples,
                question=original_case_chosen['question'],
                original_solution=original_case_chosen['answer']
            )

            stage1_text = askAPI(stage1_prompt, "gpt-5.4")

            try:
                stage1_data = json.loads(stage1_text)
            except Exception as e:
                print("json.loads error:", e)

            # error_plan = stage1_data["error_plan"]
            error_plan = stage1_data
            error_types = []

            for error in error_plan["root_errors"]:
                error_types.append(error["type"])

            print("\n\n")
            print("--  STAGE2  --")

            blocks = []

            for err_type in error_types:
                file_path = f"../data/examples/{err_type}_examples.json"
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                blocks.append(f"{err_type} examples:\n{content}") 
            
            relevant_single_error_examples = "\n\n".join(blocks)

            with open("../samples/STAGE2_OUTPUT_SAMPLE.json", "r", encoding="utf-8") as f:
                multi_error_case_examples = f.read()

            stage2_prompt = STAGE2_PROMPT_TEMPLATE.format(
                relevant_single_error_examples=relevant_single_error_examples,
                multi_error_case_examples=multi_error_case_examples,
                question=original_case_chosen['question'],
                original_solution=original_case_chosen['answer'],
                error_plan=error_plan
            )

            stage2_text = askAPI(stage2_prompt, "gpt-5.4")

            # print("--output stage2 text--\n")
            # print(stage2_text)
            try:
                stage2_data = json.loads(stage2_text)
            except Exception as e:
                print("json.loads error:", e)

            with open(f"../data/generated/ErrorMWP/{source_dataset}/{num_steps}_steps.jsonl", 'a', encoding="utf8") as file:
                json.dump(
                    stage2_data,
                    file,
                    ensure_ascii=False
                )
                file.write("\n")
            iterator += 1


if __name__ == "__main__":
    main()