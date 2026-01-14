1. The mock datasets consists of:
    mock_dataset_v1.zip
    Queries.json
2. The Queries.json format is:
       {
        "query_num": "<>",
        "query": "xxxx yyyy zzzz"
    }

The participanst are requested to submit their predictions for the files in the following format:
    1. For each query from the Queries.json, a corresponding json (query_<query_num>.json) should be submitted. The json format is shown below:
        {"query": "xxxx yyyy zzzz", 
        "response": ["doc_name1",
                    "doc_name2",
                    "doc_name3",
                    "doc_name4",
                    "doc_name5",
                    ]}
        We are looking our TOP_K = 5.
    2. The final submission should be zipped folder containing indiviual jsons with the naming convention mentioned above.The final zip file name may be PS04_TEAM_NAME.zip

    3. Thanks and all the best.
# test
