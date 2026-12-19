
UNRESTRICTED = "*"

class WhitelistBuilder:
    def __init__(self):
        # execution_id -> "*" | dict[info_type, "*" | set[source_type]]
        self._data: dict[str, str | dict[str, str | set[str]]] = {}
        self._authorization: list[str] = []
        self._description: list[str] = []
        self._source_id = ""

    def allow_all_info(self, execution_id: str) -> None:
        self._data[execution_id] = UNRESTRICTED

    def set_source_id(self, execution_id_source: str):
        self._source_id = execution_id_source

    def allow_info_type(self, execution_id: str, info_type: str, source_type: str | None = None) -> None:
        exec_entry = self._data.get(execution_id)
        if exec_entry == UNRESTRICTED:
            return  # Already unrestricted at execution level

        if exec_entry is None:
            exec_entry = {}
            self._data[execution_id] = exec_entry

        if not source_type:
            exec_entry[info_type] = UNRESTRICTED
            return

        current_sources = exec_entry.get(info_type)
        if current_sources == UNRESTRICTED:
            return  # Already unrestricted at info_type level

        if current_sources is None:
            current_sources = set()
            exec_entry[info_type] = current_sources

        current_sources.add(source_type)

    def add_description(self, edge_description):
        self._description.append(edge_description)

    def get_whitelist_description(self):
        whitelist_system_prompt = "BACKGROUND:\nYou will have access to the following\n## limited_info_search context whitelist\n"
        for target_execution_id, info_type_whitelist in self._data.items():
            whitelist_system_prompt += f"### within execution_id {target_execution_id}\n"
            if info_type_whitelist == UNRESTRICTED :
                whitelist_system_prompt += "* you have unrestricted `info_type` and `source_type` access\n"
            else:
                for info_type, source_type_whitelist in info_type_whitelist.items():
                    whitelist_system_prompt += f"you have `info_type` {info_type} access\n"
                    if source_type_whitelist  == UNRESTRICTED :
                        whitelist_system_prompt += "* with unrestricted `source_type` access\n"
                    else:
                        whitelist_system_prompt += "with `source_type` access to\n"
                        for source_type in source_type_whitelist:
                            whitelist_system_prompt += f"* {source_type}\n"
                
        return whitelist_system_prompt
            
    def build_for_edge_creation(self) -> dict[str, dict[str, list[str]]]:
        result: dict[str, dict[str, list[str]]] = {}
        for eid, info_map in self._data.items():
            if info_map == UNRESTRICTED:
                result[eid] = {}
            else:
                result[eid] = {
                    itype: [] if sources == UNRESTRICTED else sorted(sources)
                    for itype, sources in info_map.items()
                }
        return result, self._source_id, self.get_whitelist_description()+f"\n\nMISSION:\n# investigate and add edges from execution_id {self._source_id}\n## proposed links:\n"+"\n\n".join(self._description)

            
    def build_for_context_expansion(self) -> dict[str, dict[str, list[str]]]:
        result: dict[str, dict[str, list[str]]] = {}
        for eid, info_map in self._data.items():
            if info_map == UNRESTRICTED:
                result[eid] = {}
            else:
                result[eid] = {
                    itype: [] if sources == UNRESTRICTED else sorted(sources)
                    for itype, sources in info_map.items()
                }
        return result, self.get_whitelist_description()+f"\n\nMISSION:\n# investigate this context and create the prompt for the worker:\n"+"\n\n".join(self._description)
