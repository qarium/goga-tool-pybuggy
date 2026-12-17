"""Tests for the `WebConfigKeys` enum of the `goga_tool_pybuggy.plugins.web_plugin` module.

Covers the fixed 25-member key set of the grouped layout in contract order, the top-level
allowlist role, the agent-scalar mirror of the flat field names, and the facade re-export.
"""

import typing as t

from goga_tool_pybuggy.plugins import defaults as plugin_defaults
from goga_tool_pybuggy.plugins.web_plugin import WebConfigKeys
from prettyplay import PrettyConfig

# The contract member list: (name, value) pairs in contract order — the declaration order the
# documenter walks the nested zone in and the consumers read data-driven.
_CONTRACT_MEMBERS: t.Final[list[tuple[str, str]]] = [
    ("FILENAME", "web.yml"),
    ("STRICT", "strict"),
    ("BASE_URL", "base_url"),
    ("AGENT", "agent"),
    ("BROWSER", "browser"),
    ("AGENT_PROVIDER", "agent.provider"),
    ("AGENT_BASE_URL", "agent.base_url"),
    ("AGENT_MODEL", "agent.model"),
    ("AGENT_GENERATION_MODEL", "agent.generation_model"),
    ("AGENT_CLASSIFICATION_MODEL", "agent.classification_model"),
    ("AGENT_GENERATION_PROMPT", "agent.generation_prompt"),
    ("AGENT_CLASSIFICATION_PROMPT", "agent.classification_prompt"),
    ("AGENT_INTERACTIVE", "agent.interactive"),
    ("AGENT_GENERATION_ATTEMPTS", "agent.generation_attempts"),
    ("AGENT_HEALING_ATTEMPTS", "agent.healing_attempts"),
    ("AGENT_LLM_REQUEST_ATTEMPTS", "agent.llm_request_attempts"),
    ("AGENT_REQUEST_MAX_TOKENS", "agent.request_max_tokens"),
    ("AGENT_SEND_SCREENSHOTS", "agent.send_screenshots"),
    ("AGENT_SEND_STRUCTURE", "agent.send_structure"),
    ("AGENT_GENERATION_APPROVE", "agent.generation_approve"),
    ("AGENT_PROBE_TIMEOUT", "agent.probe_timeout"),
    ("AGENT_CACHE_ROOT", "agent.cache_root"),
    ("AGENT_POLLING", "agent.polling"),
    ("AGENT_POLLING_TIMEOUT", "agent.polling.timeout"),
    ("AGENT_POLLING_DELAY", "agent.polling.delay"),
]


class TestWebConfigKeysContract:
    """Contract tests for the `WebConfigKeys` enum."""

    def test_web_config_keys_importable_from_location(self):
        """`WebConfigKeys` lives on the `plugins.web_plugin` module and is re-exported by the facade."""
        import goga_tool_pybuggy.plugins as plugins_module
        import goga_tool_pybuggy.plugins.web_plugin as web_plugin_module

        assert web_plugin_module.WebConfigKeys is WebConfigKeys
        assert plugins_module.WebConfigKeys is WebConfigKeys
        assert "WebConfigKeys" in plugins_module.__all__

    def test_web_config_keys_exposes_twenty_five_members(self):
        """The enum carries exactly the 25 contract members — no extras, none missing."""
        assert len(WebConfigKeys) == 25

    def test_web_config_keys_members_contract_order_exact_values(self):
        """Members appear in contract order with the exact full key paths of the grouped layout."""
        assert [(member.name, member.value) for member in WebConfigKeys] == _CONTRACT_MEMBERS

    def test_web_config_keys_values_are_str(self):
        """Every member value is a plain `str` (the full `web.yml` key path)."""
        assert all(isinstance(member.value, str) for member in WebConfigKeys)


class TestWebConfigKeysLogic:
    """Logic tests for the `WebConfigKeys` enum."""

    def test_web_config_keys_filename_names_the_document(self):
        # FILENAME names the document file; the plugins cell's WEB_CONFIG_FILE constant binds the
        # plugin config and gates the installation — both name the same document.
        assert WebConfigKeys.FILENAME.value == "web.yml"
        assert plugin_defaults.WEB_CONFIG_FILE == ".goga/tools/pybuggy/web.yml"

    def test_web_config_keys_top_level_members_are_the_allowlist(self):
        # The top-level members double as the configure-time top-level allowlist — the hard cut
        # of the former flat layout judges every document key against exactly this set.
        top_level = {
            WebConfigKeys.STRICT.value,
            WebConfigKeys.BASE_URL.value,
            WebConfigKeys.AGENT.value,
            WebConfigKeys.BROWSER.value,
        }

        assert top_level == {"strict", "base_url", "agent", "browser"}

    def test_web_config_keys_agent_scalars_mirror_flat_fields(self):
        # The agent scalar tails equal the flat PrettyConfig field names — the mapping table of
        # the configure step rides on it (the drift guard: a renamed library field fails here).
        # The polling subgroup is a group marker, not a scalar; its two members map onto the
        # flat polling pair by their full dotted paths.
        agent_scalars = [
            member
            for member in WebConfigKeys
            if member.value.startswith(f"{WebConfigKeys.AGENT.value}.")
            and member is not WebConfigKeys.AGENT_POLLING
            and "." not in member.value.partition(".")[2]
        ]
        tails = [member.value.split(".", 1)[1] for member in agent_scalars]

        assert tails == [
            "provider",
            "base_url",
            "model",
            "generation_model",
            "classification_model",
            "generation_prompt",
            "classification_prompt",
            "interactive",
            "generation_attempts",
            "healing_attempts",
            "llm_request_attempts",
            "request_max_tokens",
            "send_screenshots",
            "send_structure",
            "generation_approve",
            "probe_timeout",
            "cache_root",
        ]
        # The mirror is enforced against the live model — every scalar tail is a flat library
        # field, so a renamed field fails here, at the contract surface, not deep in the walk.
        assert set(tails) <= set(PrettyConfig.model_fields)
        assert WebConfigKeys.AGENT_POLLING_TIMEOUT.value == "agent.polling.timeout"
        assert WebConfigKeys.AGENT_POLLING_DELAY.value == "agent.polling.delay"
