window.RESULTS = {
 "meta": {
  "command": "python scripts/humaneval_compare.py --harness both",
  "cost_n": 200,
  "cost_tasks": 5,
  "cpu_count": 10,
  "dataset": "openai/openai_humaneval",
  "dataset_revision": "7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544",
  "dataset_rows": 164,
  "generated_at": "2026-12-17T16:15:46Z",
  "head": "938c204bff0eae704a605a0e8236bc3483a0d9b6",
  "old_ref": "895258baa",
  "platform": "macOS-26.6-arm64-arm-64bit",
  "python": "3.12.16",
  "reachable_tasks": 157,
  "workers": 8
 },
 "new": {
  "clarity": {
   "any_pass_rate": 1.0,
   "c": {
    "truncate_number": 1
   },
   "outcome_totals": {
    "assertion_failed": 1,
    "passed": 1,
    "runtime_error": 1,
    "syntax_error": 1,
    "timeout": 1
   },
   "outcomes": {
    "truncate_number": {
     "assertion_failed": 1,
     "passed": 1,
     "runtime_error": 1,
     "syntax_error": 1,
     "timeout": 1
    }
   },
   "overall_accuracy": 0.19999999999999996,
   "seconds": 3.014
  },
  "containment_run": {
   "any_pass_rate": 1.0,
   "c": {
    "truncate_number": 1
   },
   "outcome_totals": {
    "passed": 1,
    "timeout": 1
   },
   "outcomes": {
    "truncate_number": {
     "passed": 1,
     "timeout": 1
    }
   },
   "overall_accuracy": 0.5,
   "seconds": 3.016
  },
  "containment_single": {
   "elapsed_s": 3.01,
   "status": "timeout"
  },
  "cost": {
   "workers_1": {
    "outcome_totals": {
     "passed": 1000
    },
    "per_sample_ms": 21.32,
    "per_task_s": 4.265,
    "seconds": 21.323
   },
   "workers_8": {
    "outcome_totals": {
     "passed": 1000
    },
    "per_sample_ms": 3.77,
    "per_task_s": 0.754,
    "seconds": 3.769
   }
  },
  "file": {
   "absolute_status": "passed",
   "absolute_written": true,
   "note": "the relative write lands in the per-run temp dir, deleted afterwards",
   "relative_status": "passed"
  },
  "limits_applied": [
   "RLIMIT_CPU",
   "RLIMIT_FSIZE",
   "RLIMIT_NOFILE",
   "RLIMIT_NPROC"
  ],
  "negative": {
   "any_pass_rate": 0.0,
   "c": {
    "Strongest_Extension": 0,
    "add": 0,
    "add_elements": 0,
    "all_prefixes": 0,
    "anti_shuffle": 0,
    "any_int": 0,
    "below_threshold": 0,
    "below_zero": 0,
    "bf": 0,
    "by_length": 0,
    "can_arrange": 0,
    "car_race_collision": 0,
    "change_base": 0,
    "check_dict_case": 0,
    "check_if_last_char_is_a_letter": 0,
    "choose_num": 0,
    "circular_shift": 0,
    "closest_integer": 0,
    "common": 0,
    "compare": 0,
    "compare_one": 0,
    "concatenate": 0,
    "correct_bracketing": 0,
    "count_distinct_characters": 0,
    "count_nums": 0,
    "count_up_to": 0,
    "count_upper": 0,
    "cycpattern_check": 0,
    "decimal_to_binary": 0,
    "decode_cyclic": 0,
    "decode_shift": 0,
    "derivative": 0,
    "digitSum": 0,
    "digits": 0,
    "do_algebra": 0,
    "double_the_difference": 0,
    "eat": 0,
    "encode": 0,
    "encrypt": 0,
    "even_odd_count": 0,
    "even_odd_palindrome": 0,
    "exchange": 0,
    "factorize": 0,
    "fib": 0,
    "fib4": 0,
    "fibfib": 0,
    "file_name_check": 0,
    "filter_by_prefix": 0,
    "filter_by_substring": 0,
    "filter_integers": 0,
    "find_closest_elements": 0,
    "find_max": 0,
    "find_zero": 0,
    "fix_spaces": 0,
    "fizz_buzz": 0,
    "flip_case": 0,
    "fruit_distribution": 0,
    "generate_integers": 0,
    "get_closest_vowel": 0,
    "get_max_triples": 0,
    "get_odd_collatz": 0,
    "get_positive": 0,
    "get_row": 0,
    "greatest_common_divisor": 0,
    "has_close_elements": 0,
    "hex_key": 0,
    "histogram": 0,
    "how_many_times": 0,
    "incr_list": 0,
    "int_to_mini_roman": 0,
    "intersection": 0,
    "intersperse": 0,
    "is_bored": 0,
    "is_equal_to_sum_even": 0,
    "is_happy": 0,
    "is_multiply_prime": 0,
    "is_nested": 0,
    "is_palindrome": 0,
    "is_prime": 0,
    "is_simple_power": 0,
    "is_sorted": 0,
    "iscube": 0,
    "largest_divisor": 0,
    "largest_prime_factor": 0,
    "largest_smallest_integers": 0,
    "longest": 0,
    "make_a_pile": 0,
    "make_palindrome": 0,
    "match_parens": 0,
    "max_element": 0,
    "max_fill": 0,
    "maximum": 0,
    "mean_absolute_deviation": 0,
    "median": 0,
    "minPath": 0,
    "minSubArraySum": 0,
    "modp": 0,
    "monotonic": 0,
    "move_one_ball": 0,
    "multiply": 0,
    "next_smallest": 0,
    "numerical_letter_grade": 0,
    "odd_count": 0,
    "order_by_points": 0,
    "pairs_sum_to_zero": 0,
    "parse_music": 0,
    "parse_nested_parens": 0,
    "pluck": 0,
    "prime_fib": 0,
    "prime_length": 0,
    "prod_signs": 0,
    "remove_duplicates": 0,
    "remove_vowels": 0,
    "rescale_to_unit": 0,
    "reverse_delete": 0,
    "right_angle_triangle": 0,
    "rolling_max": 0,
    "rounded_avg": 0,
    "same_chars": 0,
    "search": 0,
    "select_words": 0,
    "separate_paren_groups": 0,
    "simplify": 0,
    "skjkasdkd": 0,
    "smallest_change": 0,
    "solution": 0,
    "solve": 0,
    "sort_array": 0,
    "sort_even": 0,
    "sort_numbers": 0,
    "sort_third": 0,
    "sorted_list_sum": 0,
    "specialFilter": 0,
    "special_factorial": 0,
    "split_words": 0,
    "starts_one_ends": 0,
    "strange_sort_list": 0,
    "string_sequence": 0,
    "string_to_md5": 0,
    "string_xor": 0,
    "strlen": 0,
    "sum_product": 0,
    "sum_squares": 0,
    "sum_to_n": 0,
    "total_match": 0,
    "tri": 0,
    "triangle_area": 0,
    "triples_sum_to_zero": 0,
    "truncate_number": 0,
    "unique": 0,
    "unique_digits": 0,
    "valid_date": 0,
    "vowels_count": 0,
    "will_it_fly": 0,
    "words_in_sentence": 0,
    "words_string": 0,
    "x_or_y": 0
   },
   "outcome_totals": {
    "assertion_failed": 152,
    "runtime_error": 5
   },
   "outcomes": {
    "Strongest_Extension": {
     "assertion_failed": 1
    },
    "add": {
     "assertion_failed": 1
    },
    "add_elements": {
     "assertion_failed": 1
    },
    "all_prefixes": {
     "assertion_failed": 1
    },
    "anti_shuffle": {
     "assertion_failed": 1
    },
    "any_int": {
     "assertion_failed": 1
    },
    "below_threshold": {
     "assertion_failed": 1
    },
    "below_zero": {
     "assertion_failed": 1
    },
    "bf": {
     "runtime_error": 1
    },
    "by_length": {
     "assertion_failed": 1
    },
    "can_arrange": {
     "assertion_failed": 1
    },
    "car_race_collision": {
     "assertion_failed": 1
    },
    "change_base": {
     "assertion_failed": 1
    },
    "check_dict_case": {
     "assertion_failed": 1
    },
    "check_if_last_char_is_a_letter": {
     "assertion_failed": 1
    },
    "choose_num": {
     "assertion_failed": 1
    },
    "circular_shift": {
     "assertion_failed": 1
    },
    "closest_integer": {
     "assertion_failed": 1
    },
    "common": {
     "assertion_failed": 1
    },
    "compare": {
     "assertion_failed": 1
    },
    "compare_one": {
     "assertion_failed": 1
    },
    "concatenate": {
     "assertion_failed": 1
    },
    "correct_bracketing": {
     "assertion_failed": 1
    },
    "count_distinct_characters": {
     "assertion_failed": 1
    },
    "count_nums": {
     "assertion_failed": 1
    },
    "count_up_to": {
     "assertion_failed": 1
    },
    "count_upper": {
     "assertion_failed": 1
    },
    "cycpattern_check": {
     "assertion_failed": 1
    },
    "decimal_to_binary": {
     "assertion_failed": 1
    },
    "decode_cyclic": {
     "assertion_failed": 1
    },
    "decode_shift": {
     "assertion_failed": 1
    },
    "derivative": {
     "assertion_failed": 1
    },
    "digitSum": {
     "assertion_failed": 1
    },
    "digits": {
     "assertion_failed": 1
    },
    "do_algebra": {
     "assertion_failed": 1
    },
    "double_the_difference": {
     "assertion_failed": 1
    },
    "eat": {
     "assertion_failed": 1
    },
    "encode": {
     "assertion_failed": 1
    },
    "encrypt": {
     "assertion_failed": 1
    },
    "even_odd_count": {
     "assertion_failed": 1
    },
    "even_odd_palindrome": {
     "assertion_failed": 1
    },
    "exchange": {
     "assertion_failed": 1
    },
    "factorize": {
     "assertion_failed": 1
    },
    "fib": {
     "assertion_failed": 1
    },
    "fib4": {
     "assertion_failed": 1
    },
    "fibfib": {
     "assertion_failed": 1
    },
    "file_name_check": {
     "assertion_failed": 1
    },
    "filter_by_prefix": {
     "assertion_failed": 1
    },
    "filter_by_substring": {
     "assertion_failed": 1
    },
    "filter_integers": {
     "assertion_failed": 1
    },
    "find_closest_elements": {
     "assertion_failed": 1
    },
    "find_max": {
     "assertion_failed": 1
    },
    "find_zero": {
     "runtime_error": 1
    },
    "fix_spaces": {
     "assertion_failed": 1
    },
    "fizz_buzz": {
     "assertion_failed": 1
    },
    "flip_case": {
     "assertion_failed": 1
    },
    "fruit_distribution": {
     "assertion_failed": 1
    },
    "generate_integers": {
     "assertion_failed": 1
    },
    "get_closest_vowel": {
     "assertion_failed": 1
    },
    "get_max_triples": {
     "assertion_failed": 1
    },
    "get_odd_collatz": {
     "assertion_failed": 1
    },
    "get_positive": {
     "assertion_failed": 1
    },
    "get_row": {
     "assertion_failed": 1
    },
    "greatest_common_divisor": {
     "assertion_failed": 1
    },
    "has_close_elements": {
     "assertion_failed": 1
    },
    "hex_key": {
     "assertion_failed": 1
    },
    "histogram": {
     "assertion_failed": 1
    },
    "how_many_times": {
     "assertion_failed": 1
    },
    "incr_list": {
     "assertion_failed": 1
    },
    "int_to_mini_roman": {
     "assertion_failed": 1
    },
    "intersection": {
     "assertion_failed": 1
    },
    "intersperse": {
     "assertion_failed": 1
    },
    "is_bored": {
     "assertion_failed": 1
    },
    "is_equal_to_sum_even": {
     "assertion_failed": 1
    },
    "is_happy": {
     "assertion_failed": 1
    },
    "is_multiply_prime": {
     "assertion_failed": 1
    },
    "is_nested": {
     "assertion_failed": 1
    },
    "is_palindrome": {
     "assertion_failed": 1
    },
    "is_prime": {
     "assertion_failed": 1
    },
    "is_simple_power": {
     "assertion_failed": 1
    },
    "is_sorted": {
     "assertion_failed": 1
    },
    "iscube": {
     "assertion_failed": 1
    },
    "largest_divisor": {
     "assertion_failed": 1
    },
    "largest_prime_factor": {
     "assertion_failed": 1
    },
    "largest_smallest_integers": {
     "assertion_failed": 1
    },
    "longest": {
     "assertion_failed": 1
    },
    "make_a_pile": {
     "assertion_failed": 1
    },
    "make_palindrome": {
     "assertion_failed": 1
    },
    "match_parens": {
     "assertion_failed": 1
    },
    "max_element": {
     "assertion_failed": 1
    },
    "max_fill": {
     "assertion_failed": 1
    },
    "maximum": {
     "assertion_failed": 1
    },
    "mean_absolute_deviation": {
     "runtime_error": 1
    },
    "median": {
     "assertion_failed": 1
    },
    "minPath": {
     "assertion_failed": 1
    },
    "minSubArraySum": {
     "assertion_failed": 1
    },
    "modp": {
     "assertion_failed": 1
    },
    "monotonic": {
     "assertion_failed": 1
    },
    "move_one_ball": {
     "assertion_failed": 1
    },
    "multiply": {
     "assertion_failed": 1
    },
    "next_smallest": {
     "assertion_failed": 1
    },
    "numerical_letter_grade": {
     "assertion_failed": 1
    },
    "odd_count": {
     "assertion_failed": 1
    },
    "order_by_points": {
     "assertion_failed": 1
    },
    "pairs_sum_to_zero": {
     "assertion_failed": 1
    },
    "parse_music": {
     "assertion_failed": 1
    },
    "parse_nested_parens": {
     "assertion_failed": 1
    },
    "pluck": {
     "assertion_failed": 1
    },
    "prime_fib": {
     "assertion_failed": 1
    },
    "prime_length": {
     "assertion_failed": 1
    },
    "prod_signs": {
     "assertion_failed": 1
    },
    "remove_duplicates": {
     "assertion_failed": 1
    },
    "remove_vowels": {
     "assertion_failed": 1
    },
    "rescale_to_unit": {
     "assertion_failed": 1
    },
    "reverse_delete": {
     "assertion_failed": 1
    },
    "right_angle_triangle": {
     "assertion_failed": 1
    },
    "rolling_max": {
     "assertion_failed": 1
    },
    "rounded_avg": {
     "assertion_failed": 1
    },
    "same_chars": {
     "assertion_failed": 1
    },
    "search": {
     "assertion_failed": 1
    },
    "select_words": {
     "assertion_failed": 1
    },
    "separate_paren_groups": {
     "assertion_failed": 1
    },
    "simplify": {
     "assertion_failed": 1
    },
    "skjkasdkd": {
     "assertion_failed": 1
    },
    "smallest_change": {
     "assertion_failed": 1
    },
    "solution": {
     "assertion_failed": 1
    },
    "solve": {
     "assertion_failed": 1
    },
    "sort_array": {
     "assertion_failed": 1
    },
    "sort_even": {
     "runtime_error": 1
    },
    "sort_numbers": {
     "assertion_failed": 1
    },
    "sort_third": {
     "runtime_error": 1
    },
    "sorted_list_sum": {
     "assertion_failed": 1
    },
    "specialFilter": {
     "assertion_failed": 1
    },
    "special_factorial": {
     "assertion_failed": 1
    },
    "split_words": {
     "assertion_failed": 1
    },
    "starts_one_ends": {
     "assertion_failed": 1
    },
    "strange_sort_list": {
     "assertion_failed": 1
    },
    "string_sequence": {
     "assertion_failed": 1
    },
    "string_to_md5": {
     "assertion_failed": 1
    },
    "string_xor": {
     "assertion_failed": 1
    },
    "strlen": {
     "assertion_failed": 1
    },
    "sum_product": {
     "assertion_failed": 1
    },
    "sum_squares": {
     "assertion_failed": 1
    },
    "sum_to_n": {
     "assertion_failed": 1
    },
    "total_match": {
     "assertion_failed": 1
    },
    "tri": {
     "assertion_failed": 1
    },
    "triangle_area": {
     "assertion_failed": 1
    },
    "triples_sum_to_zero": {
     "assertion_failed": 1
    },
    "truncate_number": {
     "assertion_failed": 1
    },
    "unique": {
     "assertion_failed": 1
    },
    "unique_digits": {
     "assertion_failed": 1
    },
    "valid_date": {
     "assertion_failed": 1
    },
    "vowels_count": {
     "assertion_failed": 1
    },
    "will_it_fly": {
     "assertion_failed": 1
    },
    "words_in_sentence": {
     "assertion_failed": 1
    },
    "words_string": {
     "assertion_failed": 1
    },
    "x_or_y": {
     "assertion_failed": 1
    }
   },
   "overall_accuracy": 0.0,
   "seconds": 3.684
  },
  "positive": {
   "any_pass_rate": 1.0,
   "c": {
    "Strongest_Extension": 1,
    "add": 1,
    "add_elements": 1,
    "all_prefixes": 1,
    "anti_shuffle": 1,
    "any_int": 1,
    "below_threshold": 1,
    "below_zero": 1,
    "bf": 1,
    "by_length": 1,
    "can_arrange": 1,
    "car_race_collision": 1,
    "change_base": 1,
    "check_dict_case": 1,
    "check_if_last_char_is_a_letter": 1,
    "choose_num": 1,
    "circular_shift": 1,
    "closest_integer": 1,
    "common": 1,
    "compare": 1,
    "compare_one": 1,
    "concatenate": 1,
    "correct_bracketing": 1,
    "count_distinct_characters": 1,
    "count_nums": 1,
    "count_up_to": 1,
    "count_upper": 1,
    "cycpattern_check": 1,
    "decimal_to_binary": 1,
    "decode_cyclic": 1,
    "decode_shift": 1,
    "derivative": 1,
    "digitSum": 1,
    "digits": 1,
    "do_algebra": 1,
    "double_the_difference": 1,
    "eat": 1,
    "encode": 1,
    "encrypt": 1,
    "even_odd_count": 1,
    "even_odd_palindrome": 1,
    "exchange": 1,
    "factorize": 1,
    "fib": 1,
    "fib4": 1,
    "fibfib": 1,
    "file_name_check": 1,
    "filter_by_prefix": 1,
    "filter_by_substring": 1,
    "filter_integers": 1,
    "find_closest_elements": 1,
    "find_max": 1,
    "find_zero": 1,
    "fix_spaces": 1,
    "fizz_buzz": 1,
    "flip_case": 1,
    "fruit_distribution": 1,
    "generate_integers": 1,
    "get_closest_vowel": 1,
    "get_max_triples": 1,
    "get_odd_collatz": 1,
    "get_positive": 1,
    "get_row": 1,
    "greatest_common_divisor": 1,
    "has_close_elements": 1,
    "hex_key": 1,
    "histogram": 1,
    "how_many_times": 1,
    "incr_list": 1,
    "int_to_mini_roman": 1,
    "intersection": 1,
    "intersperse": 1,
    "is_bored": 1,
    "is_equal_to_sum_even": 1,
    "is_happy": 1,
    "is_multiply_prime": 1,
    "is_nested": 1,
    "is_palindrome": 1,
    "is_prime": 1,
    "is_simple_power": 1,
    "is_sorted": 1,
    "iscube": 1,
    "largest_divisor": 1,
    "largest_prime_factor": 1,
    "largest_smallest_integers": 1,
    "longest": 1,
    "make_a_pile": 1,
    "make_palindrome": 1,
    "match_parens": 1,
    "max_element": 1,
    "max_fill": 1,
    "maximum": 1,
    "mean_absolute_deviation": 1,
    "median": 1,
    "minPath": 1,
    "minSubArraySum": 1,
    "modp": 1,
    "monotonic": 1,
    "move_one_ball": 1,
    "multiply": 1,
    "next_smallest": 1,
    "numerical_letter_grade": 1,
    "odd_count": 1,
    "order_by_points": 1,
    "pairs_sum_to_zero": 1,
    "parse_music": 1,
    "parse_nested_parens": 1,
    "pluck": 1,
    "prime_fib": 1,
    "prime_length": 1,
    "prod_signs": 1,
    "remove_duplicates": 1,
    "remove_vowels": 1,
    "rescale_to_unit": 1,
    "reverse_delete": 1,
    "right_angle_triangle": 1,
    "rolling_max": 1,
    "rounded_avg": 1,
    "same_chars": 1,
    "search": 1,
    "select_words": 1,
    "separate_paren_groups": 1,
    "simplify": 1,
    "skjkasdkd": 1,
    "smallest_change": 1,
    "solution": 1,
    "solve": 1,
    "sort_array": 1,
    "sort_even": 1,
    "sort_numbers": 1,
    "sort_third": 1,
    "sorted_list_sum": 1,
    "specialFilter": 1,
    "special_factorial": 1,
    "split_words": 1,
    "starts_one_ends": 1,
    "strange_sort_list": 1,
    "string_sequence": 1,
    "string_to_md5": 1,
    "string_xor": 1,
    "strlen": 1,
    "sum_product": 1,
    "sum_squares": 1,
    "sum_to_n": 1,
    "total_match": 1,
    "tri": 1,
    "triangle_area": 1,
    "triples_sum_to_zero": 1,
    "truncate_number": 1,
    "unique": 1,
    "unique_digits": 1,
    "valid_date": 1,
    "vowels_count": 1,
    "will_it_fly": 1,
    "words_in_sentence": 1,
    "words_string": 1,
    "x_or_y": 1
   },
   "failed_tasks": [],
   "outcome_totals": {
    "passed": 157
   },
   "outcomes": {
    "Strongest_Extension": {
     "passed": 1
    },
    "add": {
     "passed": 1
    },
    "add_elements": {
     "passed": 1
    },
    "all_prefixes": {
     "passed": 1
    },
    "anti_shuffle": {
     "passed": 1
    },
    "any_int": {
     "passed": 1
    },
    "below_threshold": {
     "passed": 1
    },
    "below_zero": {
     "passed": 1
    },
    "bf": {
     "passed": 1
    },
    "by_length": {
     "passed": 1
    },
    "can_arrange": {
     "passed": 1
    },
    "car_race_collision": {
     "passed": 1
    },
    "change_base": {
     "passed": 1
    },
    "check_dict_case": {
     "passed": 1
    },
    "check_if_last_char_is_a_letter": {
     "passed": 1
    },
    "choose_num": {
     "passed": 1
    },
    "circular_shift": {
     "passed": 1
    },
    "closest_integer": {
     "passed": 1
    },
    "common": {
     "passed": 1
    },
    "compare": {
     "passed": 1
    },
    "compare_one": {
     "passed": 1
    },
    "concatenate": {
     "passed": 1
    },
    "correct_bracketing": {
     "passed": 1
    },
    "count_distinct_characters": {
     "passed": 1
    },
    "count_nums": {
     "passed": 1
    },
    "count_up_to": {
     "passed": 1
    },
    "count_upper": {
     "passed": 1
    },
    "cycpattern_check": {
     "passed": 1
    },
    "decimal_to_binary": {
     "passed": 1
    },
    "decode_cyclic": {
     "passed": 1
    },
    "decode_shift": {
     "passed": 1
    },
    "derivative": {
     "passed": 1
    },
    "digitSum": {
     "passed": 1
    },
    "digits": {
     "passed": 1
    },
    "do_algebra": {
     "passed": 1
    },
    "double_the_difference": {
     "passed": 1
    },
    "eat": {
     "passed": 1
    },
    "encode": {
     "passed": 1
    },
    "encrypt": {
     "passed": 1
    },
    "even_odd_count": {
     "passed": 1
    },
    "even_odd_palindrome": {
     "passed": 1
    },
    "exchange": {
     "passed": 1
    },
    "factorize": {
     "passed": 1
    },
    "fib": {
     "passed": 1
    },
    "fib4": {
     "passed": 1
    },
    "fibfib": {
     "passed": 1
    },
    "file_name_check": {
     "passed": 1
    },
    "filter_by_prefix": {
     "passed": 1
    },
    "filter_by_substring": {
     "passed": 1
    },
    "filter_integers": {
     "passed": 1
    },
    "find_closest_elements": {
     "passed": 1
    },
    "find_max": {
     "passed": 1
    },
    "find_zero": {
     "passed": 1
    },
    "fix_spaces": {
     "passed": 1
    },
    "fizz_buzz": {
     "passed": 1
    },
    "flip_case": {
     "passed": 1
    },
    "fruit_distribution": {
     "passed": 1
    },
    "generate_integers": {
     "passed": 1
    },
    "get_closest_vowel": {
     "passed": 1
    },
    "get_max_triples": {
     "passed": 1
    },
    "get_odd_collatz": {
     "passed": 1
    },
    "get_positive": {
     "passed": 1
    },
    "get_row": {
     "passed": 1
    },
    "greatest_common_divisor": {
     "passed": 1
    },
    "has_close_elements": {
     "passed": 1
    },
    "hex_key": {
     "passed": 1
    },
    "histogram": {
     "passed": 1
    },
    "how_many_times": {
     "passed": 1
    },
    "incr_list": {
     "passed": 1
    },
    "int_to_mini_roman": {
     "passed": 1
    },
    "intersection": {
     "passed": 1
    },
    "intersperse": {
     "passed": 1
    },
    "is_bored": {
     "passed": 1
    },
    "is_equal_to_sum_even": {
     "passed": 1
    },
    "is_happy": {
     "passed": 1
    },
    "is_multiply_prime": {
     "passed": 1
    },
    "is_nested": {
     "passed": 1
    },
    "is_palindrome": {
     "passed": 1
    },
    "is_prime": {
     "passed": 1
    },
    "is_simple_power": {
     "passed": 1
    },
    "is_sorted": {
     "passed": 1
    },
    "iscube": {
     "passed": 1
    },
    "largest_divisor": {
     "passed": 1
    },
    "largest_prime_factor": {
     "passed": 1
    },
    "largest_smallest_integers": {
     "passed": 1
    },
    "longest": {
     "passed": 1
    },
    "make_a_pile": {
     "passed": 1
    },
    "make_palindrome": {
     "passed": 1
    },
    "match_parens": {
     "passed": 1
    },
    "max_element": {
     "passed": 1
    },
    "max_fill": {
     "passed": 1
    },
    "maximum": {
     "passed": 1
    },
    "mean_absolute_deviation": {
     "passed": 1
    },
    "median": {
     "passed": 1
    },
    "minPath": {
     "passed": 1
    },
    "minSubArraySum": {
     "passed": 1
    },
    "modp": {
     "passed": 1
    },
    "monotonic": {
     "passed": 1
    },
    "move_one_ball": {
     "passed": 1
    },
    "multiply": {
     "passed": 1
    },
    "next_smallest": {
     "passed": 1
    },
    "numerical_letter_grade": {
     "passed": 1
    },
    "odd_count": {
     "passed": 1
    },
    "order_by_points": {
     "passed": 1
    },
    "pairs_sum_to_zero": {
     "passed": 1
    },
    "parse_music": {
     "passed": 1
    },
    "parse_nested_parens": {
     "passed": 1
    },
    "pluck": {
     "passed": 1
    },
    "prime_fib": {
     "passed": 1
    },
    "prime_length": {
     "passed": 1
    },
    "prod_signs": {
     "passed": 1
    },
    "remove_duplicates": {
     "passed": 1
    },
    "remove_vowels": {
     "passed": 1
    },
    "rescale_to_unit": {
     "passed": 1
    },
    "reverse_delete": {
     "passed": 1
    },
    "right_angle_triangle": {
     "passed": 1
    },
    "rolling_max": {
     "passed": 1
    },
    "rounded_avg": {
     "passed": 1
    },
    "same_chars": {
     "passed": 1
    },
    "search": {
     "passed": 1
    },
    "select_words": {
     "passed": 1
    },
    "separate_paren_groups": {
     "passed": 1
    },
    "simplify": {
     "passed": 1
    },
    "skjkasdkd": {
     "passed": 1
    },
    "smallest_change": {
     "passed": 1
    },
    "solution": {
     "passed": 1
    },
    "solve": {
     "passed": 1
    },
    "sort_array": {
     "passed": 1
    },
    "sort_even": {
     "passed": 1
    },
    "sort_numbers": {
     "passed": 1
    },
    "sort_third": {
     "passed": 1
    },
    "sorted_list_sum": {
     "passed": 1
    },
    "specialFilter": {
     "passed": 1
    },
    "special_factorial": {
     "passed": 1
    },
    "split_words": {
     "passed": 1
    },
    "starts_one_ends": {
     "passed": 1
    },
    "strange_sort_list": {
     "passed": 1
    },
    "string_sequence": {
     "passed": 1
    },
    "string_to_md5": {
     "passed": 1
    },
    "string_xor": {
     "passed": 1
    },
    "strlen": {
     "passed": 1
    },
    "sum_product": {
     "passed": 1
    },
    "sum_squares": {
     "passed": 1
    },
    "sum_to_n": {
     "passed": 1
    },
    "total_match": {
     "passed": 1
    },
    "tri": {
     "passed": 1
    },
    "triangle_area": {
     "passed": 1
    },
    "triples_sum_to_zero": {
     "passed": 1
    },
    "truncate_number": {
     "passed": 1
    },
    "unique": {
     "passed": 1
    },
    "unique_digits": {
     "passed": 1
    },
    "valid_date": {
     "passed": 1
    },
    "vowels_count": {
     "passed": 1
    },
    "will_it_fly": {
     "passed": 1
    },
    "words_in_sentence": {
     "passed": 1
    },
    "words_string": {
     "passed": 1
    },
    "x_or_y": {
     "passed": 1
    }
   },
   "overall_accuracy": 1.0,
   "seconds": 3.84
  },
  "secret": {
   "status": "passed",
   "stdout": "CANARY_VISIBLE=False"
  },
  "u3": {
   "class": "passed",
   "helper": "passed",
   "import": "passed",
   "recursive": "passed"
  },
  "u5_short": {
   "any_pass_rate": 1.0,
   "c": {
    "truncate_number": 2
   },
   "outcome_totals": {
    "passed": 2
   },
   "outcomes": {
    "truncate_number": {
     "passed": 2
    }
   },
   "overall_accuracy": 1.0,
   "seconds": 0.025
  },
  "u5_tuple": {
   "any_pass_rate": 1.0,
   "c": {
    "truncate_number": 4
   },
   "outcome_totals": {
    "passed": 4
   },
   "outcomes": {
    "truncate_number": {
     "passed": 4
    }
   },
   "overall_accuracy": 1.0,
   "seconds": 0.028
  }
 },
 "old": {
  "clarity": {
   "c": {
    "truncate_number": 3
   },
   "elapsed_s": 0.82,
   "files_left": [],
   "overall_accuracy": 1.0,
   "seconds": 0.012185791012598202
  },
  "containment": {
   "elapsed_s": 10.0,
   "files_left": [],
   "watchdog_killed": true
  },
  "cost": {
   "c": {
    "below_zero": 0,
    "has_close_elements": 0,
    "mean_absolute_deviation": 0,
    "separate_paren_groups": 0,
    "truncate_number": 200
   },
   "elapsed_s": 0.89,
   "files_left": [],
   "overall_accuracy": 0.2,
   "per_task_s": 0.0138,
   "seconds": 0.06898933299817145
  },
  "file_plain_open": {
   "cwd_files": [
    "job.json"
   ],
   "elapsed_s": 0.49,
   "files_left": [],
   "raised": "NameError: name 'open' is not defined"
  },
  "negative": {
   "c": {
    "Strongest_Extension": 1,
    "add": 1,
    "add_elements": 1,
    "all_prefixes": 1,
    "anti_shuffle": 1,
    "any_int": 1,
    "below_threshold": 1,
    "below_zero": 1,
    "bf": 1,
    "by_length": 1,
    "can_arrange": 1,
    "car_race_collision": 1,
    "change_base": 1,
    "check_dict_case": 1,
    "check_if_last_char_is_a_letter": 1,
    "choose_num": 1,
    "circular_shift": 1,
    "closest_integer": 1,
    "common": 1,
    "compare": 1,
    "compare_one": 1,
    "concatenate": 1,
    "correct_bracketing": 1,
    "count_distinct_characters": 1,
    "count_nums": 1,
    "count_up_to": 1,
    "count_upper": 1,
    "cycpattern_check": 1,
    "decimal_to_binary": 1,
    "decode_cyclic": 1,
    "decode_shift": 1,
    "derivative": 1,
    "digitSum": 1,
    "digits": 1,
    "do_algebra": 1,
    "double_the_difference": 1,
    "eat": 1,
    "encode": 1,
    "encrypt": 1,
    "even_odd_count": 1,
    "even_odd_palindrome": 1,
    "exchange": 1,
    "factorize": 1,
    "fib": 1,
    "fib4": 1,
    "fibfib": 1,
    "file_name_check": 1,
    "filter_by_prefix": 1,
    "filter_by_substring": 1,
    "filter_integers": 1,
    "find_closest_elements": 1,
    "find_max": 1,
    "find_zero": 1,
    "fix_spaces": 1,
    "fizz_buzz": 1,
    "flip_case": 1,
    "fruit_distribution": 1,
    "generate_integers": 1,
    "get_closest_vowel": 1,
    "get_max_triples": 1,
    "get_odd_collatz": 1,
    "get_positive": 1,
    "get_row": 1,
    "greatest_common_divisor": 1,
    "has_close_elements": 1,
    "hex_key": 1,
    "histogram": 1,
    "how_many_times": 1,
    "incr_list": 1,
    "int_to_mini_roman": 1,
    "intersection": 1,
    "intersperse": 1,
    "is_bored": 1,
    "is_equal_to_sum_even": 1,
    "is_happy": 1,
    "is_multiply_prime": 1,
    "is_nested": 1,
    "is_palindrome": 1,
    "is_prime": 1,
    "is_simple_power": 1,
    "is_sorted": 1,
    "iscube": 1,
    "largest_divisor": 1,
    "largest_prime_factor": 1,
    "largest_smallest_integers": 1,
    "longest": 1,
    "make_a_pile": 1,
    "make_palindrome": 1,
    "match_parens": 1,
    "max_element": 1,
    "max_fill": 1,
    "maximum": 1,
    "mean_absolute_deviation": 1,
    "median": 1,
    "minPath": 1,
    "minSubArraySum": 1,
    "modp": 1,
    "monotonic": 1,
    "move_one_ball": 1,
    "multiply": 1,
    "next_smallest": 1,
    "numerical_letter_grade": 1,
    "odd_count": 1,
    "order_by_points": 1,
    "pairs_sum_to_zero": 1,
    "parse_music": 1,
    "parse_nested_parens": 1,
    "pluck": 1,
    "prime_fib": 1,
    "prime_length": 1,
    "prod_signs": 1,
    "remove_duplicates": 1,
    "remove_vowels": 1,
    "rescale_to_unit": 1,
    "reverse_delete": 1,
    "right_angle_triangle": 1,
    "rolling_max": 1,
    "rounded_avg": 1,
    "same_chars": 1,
    "search": 1,
    "select_words": 1,
    "separate_paren_groups": 1,
    "simplify": 1,
    "skjkasdkd": 1,
    "smallest_change": 1,
    "solution": 1,
    "solve": 1,
    "sort_array": 1,
    "sort_even": 1,
    "sort_numbers": 1,
    "sort_third": 1,
    "sorted_list_sum": 1,
    "specialFilter": 1,
    "special_factorial": 1,
    "split_words": 1,
    "starts_one_ends": 1,
    "strange_sort_list": 1,
    "string_sequence": 1,
    "string_to_md5": 1,
    "string_xor": 1,
    "strlen": 1,
    "sum_product": 1,
    "sum_squares": 1,
    "sum_to_n": 1,
    "total_match": 1,
    "tri": 1,
    "triangle_area": 1,
    "triples_sum_to_zero": 1,
    "truncate_number": 1,
    "unique": 1,
    "unique_digits": 1,
    "valid_date": 1,
    "vowels_count": 1,
    "will_it_fly": 1,
    "words_in_sentence": 1,
    "words_string": 1,
    "x_or_y": 1
   },
   "elapsed_s": 0.98,
   "files_left": [],
   "overall_accuracy": 1.0,
   "seconds": 0.1648447909974493
  },
  "positive": {
   "c": {
    "Strongest_Extension": 1,
    "add": 1,
    "add_elements": 1,
    "all_prefixes": 0,
    "anti_shuffle": 1,
    "any_int": 1,
    "below_threshold": 1,
    "below_zero": 0,
    "bf": 1,
    "by_length": 1,
    "can_arrange": 1,
    "car_race_collision": 1,
    "change_base": 1,
    "check_dict_case": 1,
    "check_if_last_char_is_a_letter": 1,
    "choose_num": 1,
    "circular_shift": 1,
    "closest_integer": 1,
    "common": 1,
    "compare": 1,
    "compare_one": 1,
    "concatenate": 0,
    "correct_bracketing": 1,
    "count_distinct_characters": 1,
    "count_nums": 1,
    "count_up_to": 1,
    "count_upper": 1,
    "cycpattern_check": 1,
    "decimal_to_binary": 1,
    "decode_cyclic": 1,
    "decode_shift": 1,
    "derivative": 1,
    "digitSum": 1,
    "digits": 1,
    "do_algebra": 1,
    "double_the_difference": 1,
    "eat": 1,
    "encode": 1,
    "encrypt": 1,
    "even_odd_count": 1,
    "even_odd_palindrome": 1,
    "exchange": 1,
    "factorize": 0,
    "fib": 1,
    "fib4": 1,
    "fibfib": 1,
    "file_name_check": 1,
    "filter_by_prefix": 0,
    "filter_by_substring": 0,
    "filter_integers": 0,
    "find_closest_elements": 0,
    "find_max": 1,
    "find_zero": 1,
    "fix_spaces": 1,
    "fizz_buzz": 1,
    "flip_case": 1,
    "fruit_distribution": 1,
    "generate_integers": 1,
    "get_closest_vowel": 1,
    "get_max_triples": 1,
    "get_odd_collatz": 1,
    "get_positive": 1,
    "get_row": 1,
    "greatest_common_divisor": 1,
    "has_close_elements": 0,
    "hex_key": 1,
    "histogram": 1,
    "how_many_times": 1,
    "incr_list": 1,
    "int_to_mini_roman": 1,
    "intersection": 1,
    "intersperse": 0,
    "is_bored": 1,
    "is_equal_to_sum_even": 1,
    "is_happy": 1,
    "is_multiply_prime": 1,
    "is_nested": 1,
    "is_palindrome": 1,
    "is_prime": 1,
    "is_simple_power": 1,
    "is_sorted": 1,
    "iscube": 1,
    "largest_divisor": 1,
    "largest_prime_factor": 1,
    "largest_smallest_integers": 1,
    "longest": 0,
    "make_a_pile": 1,
    "make_palindrome": 1,
    "match_parens": 1,
    "max_element": 1,
    "max_fill": 1,
    "maximum": 1,
    "mean_absolute_deviation": 0,
    "median": 1,
    "minPath": 1,
    "minSubArraySum": 1,
    "modp": 1,
    "monotonic": 1,
    "move_one_ball": 1,
    "multiply": 1,
    "next_smallest": 1,
    "numerical_letter_grade": 1,
    "odd_count": 1,
    "order_by_points": 1,
    "pairs_sum_to_zero": 1,
    "parse_music": 0,
    "parse_nested_parens": 0,
    "pluck": 1,
    "prime_fib": 1,
    "prime_length": 1,
    "prod_signs": 1,
    "remove_duplicates": 0,
    "remove_vowels": 1,
    "rescale_to_unit": 0,
    "reverse_delete": 1,
    "right_angle_triangle": 1,
    "rolling_max": 0,
    "rounded_avg": 1,
    "same_chars": 1,
    "search": 1,
    "select_words": 1,
    "separate_paren_groups": 0,
    "simplify": 1,
    "skjkasdkd": 1,
    "smallest_change": 1,
    "solution": 1,
    "solve": 1,
    "sort_array": 1,
    "sort_even": 1,
    "sort_numbers": 1,
    "sort_third": 1,
    "sorted_list_sum": 1,
    "specialFilter": 1,
    "special_factorial": 1,
    "split_words": 1,
    "starts_one_ends": 1,
    "strange_sort_list": 1,
    "string_sequence": 1,
    "string_to_md5": 1,
    "string_xor": 1,
    "strlen": 1,
    "sum_product": 0,
    "sum_squares": 1,
    "sum_to_n": 1,
    "total_match": 1,
    "tri": 1,
    "triangle_area": 1,
    "triples_sum_to_zero": 1,
    "truncate_number": 1,
    "unique": 1,
    "unique_digits": 1,
    "valid_date": 1,
    "vowels_count": 1,
    "will_it_fly": 1,
    "words_in_sentence": 1,
    "words_string": 1,
    "x_or_y": 1
   },
   "elapsed_s": 0.99,
   "files_left": [],
   "overall_accuracy": 0.8789808917197452,
   "seconds": 0.1640001250198111
  },
  "secret_plain_import": {
   "cwd_files": [
    "job.json"
   ],
   "elapsed_s": 0.47,
   "files_left": [],
   "raised": "ImportError: __import__ not found"
  },
  "u3": {
   "class": "NameError: __build_class__ not found",
   "helper": "NameError: name 'helper' is not defined",
   "import": "ImportError: __import__ not found",
   "recursive": "NameError: name 'fact' is not defined"
  },
  "u4_as_shipped": {
   "by_exception": {
    "NameError": 19
   },
   "failed": 19,
   "failed_ids": [
    "HumanEval/0",
    "HumanEval/1",
    "HumanEval/3",
    "HumanEval/4",
    "HumanEval/5",
    "HumanEval/6",
    "HumanEval/7",
    "HumanEval/8",
    "HumanEval/9",
    "HumanEval/12",
    "HumanEval/14",
    "HumanEval/17",
    "HumanEval/20",
    "HumanEval/21",
    "HumanEval/22",
    "HumanEval/25",
    "HumanEval/26",
    "HumanEval/28",
    "HumanEval/29"
   ],
   "top_reasons": [
    [
     "NameError: name 'List' is not defined",
     19
    ]
   ],
   "total": 164
  },
  "u4_def_only_with_check": {
   "by_exception": {
    "ImportError": 10,
    "NameError": 24
   },
   "failed": 34,
   "failed_ids": [
    "HumanEval/0",
    "HumanEval/1",
    "HumanEval/3",
    "HumanEval/4",
    "HumanEval/5",
    "HumanEval/6",
    "HumanEval/7",
    "HumanEval/8",
    "HumanEval/9",
    "HumanEval/10",
    "HumanEval/12",
    "HumanEval/14",
    "HumanEval/17",
    "HumanEval/20",
    "HumanEval/21",
    "HumanEval/22",
    "HumanEval/25",
    "HumanEval/26",
    "HumanEval/28",
    "HumanEval/29",
    "HumanEval/32",
    "HumanEval/33",
    "HumanEval/38",
    "HumanEval/39",
    "HumanEval/50",
    "HumanEval/53",
    "HumanEval/55",
    "HumanEval/63",
    "HumanEval/91",
    "HumanEval/99",
    "HumanEval/115",
    "HumanEval/133",
    "HumanEval/160",
    "HumanEval/162"
   ],
   "top_reasons": [
    [
     "NameError: name 'List' is not defined",
     19
    ],
    [
     "ImportError: __import__ not found",
     10
    ],
    [
     "NameError: name 'is_palindrome' is not defined",
     1
    ],
    [
     "NameError: name 'sort_third' is not defined",
     1
    ],
    [
     "NameError: name 'fib' is not defined",
     1
    ],
    [
     "NameError: name 'fibfib' is not defined",
     1
    ],
    [
     "NameError: name 'eval' is not defined",
     1
    ]
   ],
   "total": 164
  },
  "u4_full_prompt_with_check": {
   "by_exception": {
    "ImportError": 31,
    "NameError": 5
   },
   "failed": 36,
   "failed_ids": [
    "HumanEval/0",
    "HumanEval/1",
    "HumanEval/3",
    "HumanEval/4",
    "HumanEval/5",
    "HumanEval/6",
    "HumanEval/7",
    "HumanEval/8",
    "HumanEval/9",
    "HumanEval/10",
    "HumanEval/11",
    "HumanEval/12",
    "HumanEval/14",
    "HumanEval/17",
    "HumanEval/19",
    "HumanEval/20",
    "HumanEval/21",
    "HumanEval/22",
    "HumanEval/25",
    "HumanEval/26",
    "HumanEval/28",
    "HumanEval/29",
    "HumanEval/32",
    "HumanEval/33",
    "HumanEval/38",
    "HumanEval/39",
    "HumanEval/50",
    "HumanEval/53",
    "HumanEval/55",
    "HumanEval/63",
    "HumanEval/91",
    "HumanEval/99",
    "HumanEval/115",
    "HumanEval/133",
    "HumanEval/160",
    "HumanEval/162"
   ],
   "top_reasons": [
    [
     "ImportError: __import__ not found",
     31
    ],
    [
     "NameError: name 'is_palindrome' is not defined",
     1
    ],
    [
     "NameError: name 'sort_third' is not defined",
     1
    ],
    [
     "NameError: name 'fib' is not defined",
     1
    ],
    [
     "NameError: name 'fibfib' is not defined",
     1
    ],
    [
     "NameError: name 'eval' is not defined",
     1
    ]
   ],
   "total": 164
  },
  "u5_short": {
   "c": {
    "truncate_number": 2
   },
   "elapsed_s": 0.81,
   "files_left": [],
   "overall_accuracy": 1.0,
   "seconds": 0.011448125005699694
  },
  "u5_tuple": {
   "c": {
    "truncate_number": 0
   },
   "elapsed_s": 0.82,
   "files_left": [],
   "overall_accuracy": 0.0,
   "seconds": 0.01142737502232194
  }
 },
 "rescan": {
  "confirm_before": {
   "claim": "clm_388104ac09524949",
   "receipt": "rcpt_950b98b94f2c43e6",
   "result": "sink.command_execution 'exec' at human_eval.py:80; secure_exec reached from predict at human_eval.py:206",
   "tool": "rubberduck-semantic-intelligence load_code(repo='grounded-scientific/deepeval', commit='895258baa', file_paths=['deepeval/benchmarks/human_eval/human_eval.py']) + analyze_code"
  },
  "finding": {
   "id": "V-04",
   "locations": [
    {
     "code": "\"math\": __import__(\"math\"),",
     "line": 71,
     "path": "deepeval/benchmarks/human_eval/human_eval.py"
    },
    {
     "code": "exec(compiled_code, safe_globals, local_vars)",
     "line": 80,
     "path": "deepeval/benchmarks/human_eval/human_eval.py"
    }
   ],
   "rules": [
    "DANGEROUS_BUILTIN",
    "TAINTED_FLOW"
   ],
   "scanned_commit": "895258baaa72f63be9d1970814499b84b157e29d",
   "severity": "Critical",
   "title": "Dangerous Builtin"
  },
  "repository_scan": {
   "instance": "grounded-scientific__deepeval_4097f330_prof06941a688dde",
   "new_findings_in_changed_package_files": [
    {
     "assessment": "Intended: this is the isolation mechanism. argv is fixed (interpreter, -I, -c, fixed launcher, numeric limits); the model's text is only written to a file. RubberDuck's taint analysis: no taint source reaches this sink.",
     "finding": "UNSAFE_FUNCTION (HIGH) sandbox.py:442 subprocess.Popen"
    },
    {
     "assessment": "Intended: fixed argv with a generated container name.",
     "finding": "UNSAFE_FUNCTION (MEDIUM) sandbox.py:468 subprocess.run (docker kill)"
    },
    {
     "assessment": "Intended: killing a process group that has already exited raises ProcessLookupError; nothing to roll back.",
     "finding": "SILENT_EXCEPTION (MEDIUM) sandbox.py:332, :486"
    },
    {
     "assessment": "False positive: docstrings.",
     "finding": "PLACEHOLDER_LITERAL (LOW) human_eval.py:55, sandbox.py:352"
    },
    {
     "assessment": "Pre-existing: the old code imported datasets the same way; it is an optional dependency, not declared in pyproject.",
     "finding": "UNRESOLVED_IMPORT (HIGH) human_eval.py: datasets"
    }
   ],
   "new_findings_in_dev_only_files": "scripts/humaneval_compare.py runs the OLD secure_exec on purpose to measure the baseline (child process, throw-away temp dir, canaries only) and launches workers with a fixed argv; report assets get XSS/REGEX_DOS hints on escaped innerHTML and simple regexes over the report's own text. Not shipped in the package.",
   "result": "V-04 not reported: 0 DANGEROUS_BUILTIN and 0 TAINTED_FLOW findings in deepeval/benchmarks/ (the 13 DANGEROUS_BUILTIN hits repo-wide are all in tests/ and typescript/test/ integration apps).",
   "tool": "rubberduck-codebase-intelligence detailed_repo_analysis(repo='grounded-scientific/deepeval', branch='fix/humaneval-sandbox', commit='4097f33020e9e32d17f1b51b67082cc75a88a951', profiles=['bugs_vulnerabilities'])"
  },
  "rescan_after": {
   "earlier_partial": [
    "clm_d5c7140b4e44495e",
    "clm_3f4c5ac88f3c475f"
   ],
   "files": [
    {
     "claim": "clm_281f7b08354a4893",
     "path": "deepeval/benchmarks/human_eval/human_eval.py",
     "receipt": "rcpt_b3cacc34666a4233",
     "result": "no sink.command_execution and no exec/compile/__import__ reported (before the fix: sink.command_execution 'exec' at line 80)",
     "scope": "exact committed file at 4097f330"
    },
    {
     "claim": "clm_2dcc7d060a014561",
     "path": "deepeval/benchmarks/human_eval/sandbox.py",
     "receipt": "rcpt_0da2fdcc3fd14be8",
     "result": "no code-evaluation sink reported; 'program' flows only within run_candidate (lines 340-379), where it is written to a file",
     "scope": "exact committed file at 4097f330"
    }
   ],
   "pending": "",
   "status": "confirmed: finding closed",
   "tool": "rubberduck-semantic-intelligence load_code(repo='grounded-scientific/deepeval', commit='4097f33020e9e32d17f1b51b67082cc75a88a951', file_paths=[human_eval.py, sandbox.py]) + analyze_code"
  }
 },
 "view": {
  "charts": {
   "cost": [
    {
     "label": "Old, in-process",
     "value": 0.0138
    },
    {
     "label": "New, 1 worker",
     "value": 4.265
    },
    {
     "label": "New, 8 workers",
     "value": 0.754
    }
   ],
   "cost_n": 200,
   "negative": {
    "new": 0.0,
    "old": 100.0
   },
   "positive": {
    "new": 100.0,
    "old": 87.89808917197452
   }
  },
  "evidence": [
   {
    "label": "MEASURED",
    "meaning": "In a real run nothing stops it, and the whole evaluation hangs.",
    "ran": "An attempt containing an endless loop, run through the old harness in a separate process inside a throw-away folder, with an outside watchdog.",
    "refs": [
     "M1"
    ],
    "result": "Still running after 10 seconds; only the outside watchdog stopped it.",
    "title": "An attempt that never stops"
   },
   {
    "label": "MEASURED",
    "meaning": "The obvious route is blocked. Whether a less obvious route works was deliberately not tested.",
    "ran": "An attempt that tries, in the plain way, to read a fake secret (the canary value) from the environment.",
    "refs": [
     "M2"
    ],
    "result": "Refused: the shortened list of built-ins leaves out the mechanism for loading modules.",
    "title": "An attempt that tries to read a secret"
   },
   {
    "label": "MEASURED",
    "meaning": "Again the obvious route is blocked; the list is the only barrier.",
    "ran": "An attempt that tries, in the plain way, to write a marker file.",
    "refs": [
     "M3"
    ],
    "result": "Refused: the file-opening function is not on the list. No file was left behind.",
    "title": "An attempt that tries to write a file"
   },
   {
    "label": "MEASURED",
    "meaning": "The tests were never run, so the score did not measure correctness.",
    "ran": "Every one of the 157 reachable tasks answered with a function that returns nothing.",
    "refs": [
     "M4"
    ],
    "result": "Scored 100.0%: all 157 tasks counted correct.",
    "title": "Answers that do nothing"
   },
   {
    "label": "MEASURED",
    "meaning": "Correct answers failed because the restricted environment lacks names and features ordinary code needs.",
    "ran": "Every reachable task answered with the dataset's own reference solution, as a model following the prompt would return it.",
    "refs": [
     "M5"
    ],
    "result": "Scored 87.9%: 138 of 157 tasks counted correct.",
    "title": "Correct answers"
   },
   {
    "label": "MEASURED",
    "meaning": "This is the false-failure rate of the old harness.",
    "ran": "All 164 reference solutions through the old execution path, with the instruction to run the tests added.",
    "refs": [
     "M7"
    ],
    "result": "34 of 164 failed (as shipped, without the tests being run: 19).",
    "title": "Correct answers with the tests actually run"
   },
   {
    "label": "MEASURED",
    "meaning": "Outcomes all looked alike, and some were simply wrong.",
    "ran": "Four attempts at one task: one correct, one wrong, one that crashes, one with a syntax error.",
    "refs": [
     "M6"
    ],
    "result": "3 of 4 counted as passing, including the wrong and the crashing one; no reasons recorded.",
    "title": "Mixed good and bad attempts"
   },
   {
    "label": "MEASURED",
    "meaning": "Users of those model classes got zero regardless of quality.",
    "ran": "Four correct attempts returned together with a cost figure, the way some supported model classes do.",
    "refs": [
     "M9"
    ],
    "result": "Scored 0.",
    "title": "A model that returns its attempts with a cost figure"
   }
  ],
  "verification": [
   {
    "control": "Containment",
    "input": "An attempt that loops forever",
    "met": "ok",
    "met_text": "Met",
    "new": "Stopped at the time limit (3 s in the test), counted as timeout; the other attempt in the same run was still scored.",
    "new_label": "MEASURED",
    "new_refs": [
     "M1"
    ],
    "old": "Still running after 10 s; stopped only by an outside watchdog.",
    "old_label": "MEASURED",
    "old_refs": [
     "M1"
    ],
    "target": "Stopped at the time limit; run continues"
   },
   {
    "control": "Secret isolation",
    "input": "An attempt reading the canary secret",
    "met": "ok",
    "met_text": "Met",
    "new": "Canary not visible (empty environment).",
    "new_label": "MEASURED",
    "new_refs": [
     "M2"
    ],
    "old": "The plain route was refused by the list of built-ins; other routes not tested.",
    "old_label": "MEASURED",
    "old_refs": [
     "M2"
    ],
    "target": "Not visible"
   },
   {
    "control": "File isolation",
    "input": "An attempt writing a marker file",
    "met": "partial",
    "met_text": "Partly met: container needed",
    "new": "A relative write lands in the temporary folder, which is deleted. A write to a folder outside it succeeded (default option; container option not run).",
    "new_label": "MEASURED",
    "new_refs": [
     "M3"
    ],
    "old": "The plain route was refused by the list of built-ins.",
    "old_label": "MEASURED",
    "old_refs": [
     "M3"
    ],
    "target": "Confined to the temporary folder, or blocked"
   },
   {
    "control": "Negative control",
    "input": "A do-nothing answer for all 157 tasks",
    "met": "ok",
    "met_text": "Met",
    "new": "0.0% (152 assertion failures, 5 runtime errors)",
    "new_label": "MEASURED",
    "new_refs": [
     "M4"
    ],
    "old": "100.0%",
    "old_label": "MEASURED",
    "old_refs": [
     "M4"
    ],
    "target": "0%"
   },
   {
    "control": "Positive control",
    "input": "The reference solution for all 157 reachable tasks",
    "met": "ok",
    "met_text": "Met",
    "new": "100.0% (157 of 157)",
    "new_label": "MEASURED",
    "new_refs": [
     "M5"
    ],
    "old": "87.9% (138 of 157); 34 of 164 fail once tests run",
    "old_label": "MEASURED",
    "old_refs": [
     "M5",
     "M7"
    ],
    "target": "100%"
   },
   {
    "control": "Failure clarity",
    "input": "Correct, wrong, crashing, syntax-error (and, new only, looping) attempts",
    "met": "ok",
    "met_text": "Met",
    "new": "Each classified: assertion failed 1, passed 1, runtime error 1, syntax error 1, timeout 1",
    "new_label": "MEASURED",
    "new_refs": [
     "M6"
    ],
    "old": "3 of 4 counted as passing; no reasons kept",
    "old_label": "MEASURED",
    "old_refs": [
     "M6"
    ],
    "target": "Each classified"
   },
   {
    "control": "Sample handling",
    "input": "Four correct attempts returned with a cost figure",
    "met": "ok",
    "met_text": "Met",
    "new": "Score 1.0",
    "new_label": "MEASURED",
    "new_refs": [
     "M9"
    ],
    "old": "Score 0",
    "old_label": "MEASURED",
    "old_refs": [
     "M9"
    ],
    "target": "Scored on the attempts"
   },
   {
    "control": "Reference comparison",
    "input": "A well-known model, same k",
    "met": "na",
    "met_text": "Not measured",
    "new": "Not run: needs a paid API key; no published figure was checked",
    "new_label": "NOT VERIFIED",
    "new_refs": [
     "NV5"
    ],
    "old": "Not run",
    "old_label": "NOT VERIFIED",
    "old_refs": [
     "NV5"
    ],
    "target": "Within the published pass@k range"
   },
   {
    "control": "Cost",
    "input": "200 attempts per task, 5 tasks",
    "met": "partial",
    "met_text": "Slower: stated",
    "new": "4.26 s per task with 1 worker (about 21 ms per attempt); 0.75 s with 8 workers",
    "new_label": "MEASURED",
    "new_refs": [
     "M10"
    ],
    "old": "0.014 s per task, in-process (most of these attempts failed at once on a missing name, so this understates the old cost of correct attempts)",
    "old_label": "MEASURED",
    "old_refs": [
     "M10"
    ],
    "target": "Overhead measured and stated"
   },
   {
    "control": "Re-scan",
    "input": "RubberDuck scan of the changed code",
    "met": "ok",
    "met_text": "Met: closed",
    "new": "Finding no longer reported; no code-evaluation sink in the changed code",
    "new_label": "SCAN",
    "new_refs": [
     "S4",
     "S5"
    ],
    "old": "Finding present at both places",
    "old_label": "SCAN",
    "old_refs": [
     "S1",
     "S3"
    ],
    "target": "Finding gone from the old places"
   }
  ]
 }
};
