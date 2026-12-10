# 2. Normalized data + parser

**Request #2:** the original measurements parsed into machine-readable observations.

- `parse_logs.py`: parser source (reads the original 18 `.txt` files from `../01_Raw_Data/`).
- `per_packet.csv`: one **unique successful** RTT sample per request sequence number, suitable for computing RTT statistics.
- `per_event.csv`: **all parsed response events**, including `DUP!` extra replies and printed timeouts.
- `run_metadata.csv`: one row per ping run, including sent, unique received, lost, duplicate and timeout-message counts, and the corresponding raw-file SHA-256.

To regenerate from the ZIP's main folder: `py .\RTT_Mentor_Organized_By_7_Requests\02_Normalized_Data\parse_logs.py`.

Note: 20 printed timeout messages are not identical to 14 final unanswered probes. Late Echo Replies may arrive after a timeout message.
