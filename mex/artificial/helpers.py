import json
import re
from collections import OrderedDict, defaultdict
from collections.abc import Generator, Iterable, Mapping, Sequence
from io import StringIO
from itertools import count, islice
from os import PathLike
from pathlib import Path
from typing import Any, cast, get_args

from faker import Faker
from faker.typing import SeedType
from pydantic import TypeAdapter, ValidationError
from rich.progress import track
from ruamel.yaml import YAML
from ruamel.yaml.nodes import ScalarNode
from ruamel.yaml.representer import RoundTripRepresenter
from ruamel.yaml.resolver import VersionedResolver

from mex.artificial.constants import (
    DEFAULT_CHATTINESS,
    DEFAULT_COUNT,
    DEFAULT_LOCALE,
    DEFAULT_MAPPING_REFERENCE_COUNT,
    DEFAULT_MODELS,
    DEFAULT_SEED,
    MEX_PRIMARY_SOURCE,
)
from mex.artificial.dummy import DUMMY_ENTITIES_BY_IDENTIFIER_CLASS
from mex.artificial.models import DummyEntity, ExtractedItemAndRuleSet
from mex.artificial.provider import (
    AnonymizationProvider,
    BuilderProvider,
    LinkProvider,
    NumerifyPatternsProvider,
    ReferenceProvider,
    TemporalEntityProvider,
    TextProvider,
)
from mex.artificial.types import LocaleType
from mex.common.logging import logger
from mex.common.merged.main import create_merged_item
from mex.common.models import (
    EXTRACTED_MODEL_CLASSES,
    EXTRACTED_MODEL_CLASSES_BY_NAME,
    FILTER_MODEL_CLASSES_BY_NAME,
    MAPPING_MODEL_CLASSES,
    MAPPING_MODEL_CLASSES_BY_NAME,
    AnyExtractedModel,
    AnyMappingModel,
    AnyMergedModel,
)
from mex.common.transform import MExEncoder, ensure_postfix, ensure_prefix
from mex.common.types import AnyMergedIdentifier, Identifier, Validation


def create_faker(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
) -> Faker:
    """Create and initialize a new faker instance with the given settings."""
    Faker.seed(seed)
    faker = Faker(locale=locale)
    factories_by_language = {
        locale_name.split("_")[0]: factory
        for locale_name, factory in zip(faker.locales, faker.factories, strict=True)
    }
    for factory in faker.factories:
        factory.add_provider(ReferenceProvider(factory))
        factory.add_provider(LinkProvider(factory))
        factory.add_provider(NumerifyPatternsProvider(factory))
        factory.add_provider(BuilderProvider(factory))
        factory.add_provider(TextProvider(factory, chattiness))
        factory.add_provider(TemporalEntityProvider(factory))
        factory.add_provider(AnonymizationProvider(factory, factories_by_language))
    return faker


def generate_artificial_extracted_items(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
) -> Generator[AnyExtractedModel, None, None]:
    """Infinitely generate extracted items for the given settings."""
    faker = create_faker(locale, seed, chattiness)
    ids_by_type: Mapping[str, OrderedDict[AnyMergedIdentifier, None]] = defaultdict(
        OrderedDict,
        {
            MEX_PRIMARY_SOURCE.stemType: OrderedDict(
                {MEX_PRIMARY_SOURCE.stableTargetId: None}
            )
        },
    )
    yield MEX_PRIMARY_SOURCE
    while True:
        item = cast("AnyExtractedModel", faker.extracted_item(stem_types, ids_by_type))
        ids_by_type[item.stemType][item.stableTargetId] = None
        yield item


def create_artificial_extracted_items(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
    count: int = DEFAULT_COUNT,
) -> list[AnyExtractedModel]:
    """Create a list of extracted items for the given settings."""
    return list(
        islice(
            generate_artificial_extracted_items(locale, seed, chattiness, stem_types),
            count,
        )
    )


def generate_artificial_items_and_rule_sets(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
) -> Generator[ExtractedItemAndRuleSet, None, None]:
    """Infinitely generate artificial extracted items and rule-sets."""
    faker = create_faker(locale, seed, chattiness)
    ids_by_type: Mapping[str, OrderedDict[AnyMergedIdentifier, None]] = defaultdict(
        OrderedDict,
        {
            MEX_PRIMARY_SOURCE.stemType: OrderedDict(
                {MEX_PRIMARY_SOURCE.stableTargetId: None}
            )
        },
    )
    yield ExtractedItemAndRuleSet(extracted_item=MEX_PRIMARY_SOURCE)
    for index in count():
        match faker.random_int(0, 2):
            case 0:  # only extracted item
                item = faker.extracted_item(stem_types, ids_by_type)
                ids_by_type[item.stemType][item.stableTargetId] = None
                yield ExtractedItemAndRuleSet(extracted_item=item)
            case 1:  # only rule set
                rule_set = faker.standalone_rule_set(stem_types, ids_by_type, index)
                ids_by_type[rule_set.stemType][rule_set.stableTargetId] = None
                yield ExtractedItemAndRuleSet(rule_set=rule_set)
            case 2:  # extracted item and rule set
                item = faker.extracted_item(stem_types, ids_by_type)
                rule_set = faker.rule_set_for_item(item, ids_by_type)
                ids_by_type[item.stemType][item.stableTargetId] = None
                yield ExtractedItemAndRuleSet(extracted_item=item, rule_set=rule_set)


def create_artificial_items_and_rule_sets(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
    count: int = DEFAULT_COUNT,
) -> list[ExtractedItemAndRuleSet]:
    """Create a list of artificial extracted items and rule-sets."""
    return list(
        islice(
            generate_artificial_items_and_rule_sets(
                locale, seed, chattiness, stem_types
            ),
            count,
        )
    )


def generate_artificial_merged_items(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
) -> Generator[AnyMergedModel, None, None]:
    """Infinitely generate merged items for the given settings."""
    for item_combination in generate_artificial_items_and_rule_sets(
        locale, seed, chattiness, stem_types
    ):
        identifier = next(
            i.stableTargetId
            for i in (item_combination.extracted_item, item_combination.rule_set)
            if i
        )
        if merged_item := create_merged_item(
            identifier,
            [item_combination.extracted_item]
            if item_combination.extracted_item
            else [],
            item_combination.rule_set,
            validation=Validation.IGNORE,
        ):
            yield merged_item


def create_artificial_merged_items(
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
    stem_types: Sequence[str] = DEFAULT_MODELS,
    count: int = DEFAULT_COUNT,
) -> list[AnyMergedModel]:
    """Create a list of merged items for the given settings."""
    return list(
        islice(
            generate_artificial_merged_items(locale, seed, chattiness, stem_types),
            count,
        )
    )


def create_artificial_mapping_item(
    stem_type: str,
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
    chattiness: int = DEFAULT_CHATTINESS,
) -> AnyMappingModel:
    """Create a single mapping item of the given stem type."""
    faker = create_faker(locale, seed, chattiness)
    ids_by_type: Mapping[str, list[AnyMergedIdentifier]] = {
        model.stemType: [
            cast("AnyMergedIdentifier", Identifier.generate(faker.random_int()))
            for _ in range(DEFAULT_MAPPING_REFERENCE_COUNT)
        ]
        for model in EXTRACTED_MODEL_CLASSES
    }
    return cast("AnyMappingModel", faker.mapping_item(stem_type, ids_by_type))


_YAML_STR_TAG = "tag:yaml.org,2002:str"
_YAML_1_1_RESOLVER = VersionedResolver(version=(1, 1))


def _represent_str(representer: RoundTripRepresenter, value: str) -> ScalarNode:
    """Represent strings, quoting those that YAML 1.1 parsers read as non-strings.

    ruamel follows YAML 1.2, so it would leave e.g. `No` or `on` unquoted, but
    YAML 1.1 parsers like PyYAML read them as booleans.
    """
    if _YAML_1_1_RESOLVER.resolve(ScalarNode, value, (True, False)) != _YAML_STR_TAG:
        return representer.represent_scalar(_YAML_STR_TAG, value, style="'")
    return cast("ScalarNode", representer.represent_str(value))


class _YAML11SafeRepresenter(RoundTripRepresenter):
    """Round-trip representer that quotes strings YAML 1.1 reads as non-strings."""


_YAML11SafeRepresenter.add_representer(str, _represent_str)


def _strip_trailing_whitespace(text: str) -> str:
    """Strip whitespace from the end of each line of a dumped YAML string.

    Line folding can leave a space at the end of lines. That space is not part
    of plain or quoted scalars, so stripping it keeps the loaded data the same.
    """
    return "".join(line.rstrip() + "\n" for line in text.splitlines())


def dump_yaml(data: object) -> str:
    """Dump the given data into a formatted YAML string.

    Strings that YAML 1.1 parsers would read as other types are quoted and lines
    have no trailing whitespace.
    """
    yaml = YAML()
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.default_flow_style = False
    yaml.allow_unicode = True
    yaml.width = 88
    yaml.Representer = _YAML11SafeRepresenter

    stream = StringIO()
    yaml.dump(data, stream, transform=_strip_trailing_whitespace)
    return stream.getvalue()


def dump_mapping_item(item: AnyMappingModel) -> str:
    """Dump a mapping item into a formatted YAML string."""
    return dump_yaml(
        item.model_dump(
            mode="json",
            exclude={"entityType"},
            exclude_defaults=True,
            exclude_none=True,
        )
    )


def _name_words(name: str) -> list[str]:
    """Split a name into lowercase words at separators and camel case humps."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    return [word.lower() for word in re.split(r"[^A-Za-z0-9]+", spaced) if word]


def stem_type_from_path(path: PathLike[str]) -> str:
    """Derive the mapping stem type from the beginning of a mapping file name.

    The file name is split into words at dashes, underscores, dots, spaces and
    camel case humps. The stem type whose name equals the concatenation of the
    leading words is chosen, preferring the longest match. That way,
    `Resource_foo-bar.yaml`, `access-platform-bla-blup.yaml`,
    `variable-foo.yaml`, `variable_group_foo.yaml` (a variable group) and
    `accessplatform.yaml` are all supported.

    Raises:
        ValueError: If the file name does not start with any mapping stem type
    """
    stem = Path(path).stem
    words = _name_words(stem)
    leading = {"".join(words[: i + 1]) for i in range(len(words))}
    matches = [
        model.stemType
        for model in MAPPING_MODEL_CLASSES
        if model.stemType.lower() in leading
    ]
    if matches:
        return max(matches, key=len)
    msg = f"File name `{stem}` does not start with any mapping stem type"
    raise ValueError(msg)


def _drop_comments(data: Any) -> Any:  # noqa: ANN401
    """Recursively remove all `comment` keys from the given data."""
    if isinstance(data, dict):
        return {k: _drop_comments(v) for k, v in data.items() if k != "comment"}
    if isinstance(data, list):
        return [_drop_comments(item) for item in data]
    return data


def _match_shape(anonymized: Any, original: Any) -> Any:  # noqa: ANN401
    """Restrict dictionaries to the keys (and key order) of the original data.

    Validation can add keys, e.g. a detected `language` for texts without one, or
    turn strings into texts, so the anonymized data is brought back into shape.
    Keys of the original that are missing from the anonymized data, e.g. because
    the model ignores them, are dropped so no original values leak through.
    """
    if isinstance(anonymized, dict) and isinstance(original, dict):
        return {
            k: _match_shape(anonymized[k], v)
            for k, v in original.items()
            if k in anonymized
        }
    if (
        isinstance(anonymized, dict)
        and isinstance(original, str)
        and isinstance(anonymized.get("value"), str)
    ):
        # plain strings are valid shorthands for texts, keep them as strings
        return anonymized["value"]
    if isinstance(anonymized, list) and isinstance(original, list):
        return [_match_shape(a, o) for a, o in zip(anonymized, original, strict=True)]
    return anonymized


REFERENCE_VALUE_KEYS = frozenset({"forValues", "transformValues"})


def referenced_entity_groups(
    extracted_class: type[AnyExtractedModel], field_name: str
) -> list[list[DummyEntity]]:
    """Return the dummy entities a field of an extracted model may reference.

    Returns:
        One list of entities for each referenced type, e.g. persons and units,
        or an empty list if the field references none of the dummy types
    """
    if not (field := extracted_class.model_fields.get(field_name)):
        return []
    inner_types = [
        info.inner_type for info in BuilderProvider.get_all_field_infos(field)
    ]
    return [
        entities
        for identifier_class, entities in DUMMY_ENTITIES_BY_IDENTIFIER_CLASS.items()
        if any(
            isinstance(inner_type, type) and issubclass(inner_type, identifier_class)
            for inner_type in inner_types
        )
    ]


class FieldAnonymizer:
    """Anonymize source values of the fields of one extracted model.

    Used for mappings and filters alike. The same original value of a field is
    always replaced with the same synonym.
    """

    def __init__(
        self,
        stem_type: str,
        locale: LocaleType = DEFAULT_LOCALE,
        seed: SeedType = DEFAULT_SEED,
    ) -> None:
        """Create the faker and look up the extracted model of the stem type."""
        self.faker = create_faker(locale, seed)
        self.extracted_class = EXTRACTED_MODEL_CLASSES_BY_NAME[
            ensure_prefix(stem_type, "Extracted")
        ]
        self._synonyms: dict[tuple[str, str], str] = {}

    def references(self, field_name: str, values: Any) -> Any:  # noqa: ANN401
        """Replace references to persons, units or organizations with synonyms.

        Values of fields that reference none of these are returned as they are.
        """
        if not isinstance(values, list) or not (
            groups := referenced_entity_groups(self.extracted_class, field_name)
        ):
            return values
        return [
            self._synonyms.setdefault(
                (field_name, value), self.faker.similar_synonym(value, groups)
            )
            if isinstance(value, str)
            else value
            for value in values
        ]


def anonymize_mapping(
    raw_mapping: dict[str, Any],
    stem_type: str,
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
) -> dict[str, Any]:
    """Anonymize a raw mapping, as loaded from a mapping YAML file.

    All `comment` keys are removed and all `setValues` are replaced with dummy
    values of the same type, as defined by the mex-common models. Lists keep their
    length and texts roughly keep their length. Values that do not validate against
    their type are anonymized by their shape.

    For fields that reference persons, units or organizations, `forValues` and
    `transformValues` are replaced with synonyms of dummy entities of a matching
    type, that are formatted like the original, e.g. `fg 31` may become `c 1`.
    The same original value is replaced with the same synonym within a mapping.
    All other keys are kept as is.

    Args:
        raw_mapping: Mapping data loaded from YAML, need not be a valid model
        stem_type: Stem type of the mapping, e.g. `Resource`
        locale: Faker locale for the dummy values
        seed: Faker seed for the dummy values

    Returns:
        Anonymized copy of the raw mapping
    """
    anonymizer = FieldAnonymizer(stem_type, locale, seed)
    faker = anonymizer.faker
    extracted_class = anonymizer.extracted_class
    mapping_class = MAPPING_MODEL_CLASSES_BY_NAME[ensure_postfix(stem_type, "Mapping")]

    def anonymize_set_values(field_name: str, set_values: Any) -> Any:  # noqa: ANN401
        if set_values is None:
            return None
        if (mapping_field := mapping_class.model_fields.get(field_name)) and (
            extracted_field := extracted_class.model_fields.get(field_name)
        ):
            # `MappingFieldList[X]` holds setValues of type `X`
            adapter: TypeAdapter[Any] = TypeAdapter(
                get_args(mapping_field.annotation)[0]
            )
            try:
                typed = adapter.validate_python(set_values)
            except ValidationError:
                logger.warning("anonymizing invalid setValues of %s", field_name)
            else:
                dummy = faker.anonymous_value(
                    typed,
                    BuilderProvider.get_all_field_infos(extracted_field),
                    set_values,
                )
                return _match_shape(
                    adapter.dump_python(dummy, mode="json", exclude_none=True),
                    set_values,
                )
        else:
            logger.warning("anonymizing setValues of unknown field %s", field_name)
        return faker.anonymous_raw_value(set_values)

    def walk(field_name: str, data: Any) -> Any:  # noqa: ANN401
        if isinstance(data, dict):
            return {
                key: anonymize_set_values(field_name, value)
                if key == "setValues"
                else anonymizer.references(field_name, value)
                if key in REFERENCE_VALUE_KEYS
                else walk(field_name, value)
                for key, value in data.items()
            }
        if isinstance(data, list):
            return [walk(field_name, item) for item in data]
        return data

    return {
        name: walk(name, value) for name, value in _drop_comments(raw_mapping).items()
    }


FILTER_FILE_PATTERN = re.compile(r"[_-]filter$", re.IGNORECASE)


def is_filter_path(path: PathLike[str]) -> bool:
    """Check whether a file name ends in `_filter` or `-filter`."""
    return bool(FILTER_FILE_PATTERN.search(Path(path).stem))


def anonymize_filter(
    raw_filter: dict[str, Any],
    stem_type: str,
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
) -> dict[str, Any]:
    """Anonymize a raw filter, as loaded from a filter YAML file.

    All `comment` keys are removed. The `fieldInPrimarySource` of each filter field
    is taken as the name of the extracted field it filters, e.g. `contact`. For
    fields that reference persons, units or organizations, the `forValues` are
    replaced with synonyms of dummy entities, just like in mappings. Everything
    else is kept as it is.

    If the filter does not validate against its filter model, e.g. `ActivityFilter`,
    a warning is logged and the filter is still anonymized.
    """
    filter_class = FILTER_MODEL_CLASSES_BY_NAME[f"{stem_type}Filter"]
    anonymizer = FieldAnonymizer(stem_type, locale, seed)
    anonymized = cast("dict[str, Any]", _drop_comments(raw_filter))
    if isinstance(fields := anonymized.get("fields"), list):
        anonymized["fields"] = [
            _anonymize_filter_field(anonymizer, field) for field in fields
        ]
    try:
        filter_class.model_validate(anonymized)
    except ValidationError as error:
        logger.warning(
            "anonymizing invalid %s with %s validation errors",
            filter_class.__name__,
            error.error_count(),
        )
    return anonymized


def _anonymize_filter_field(anonymizer: FieldAnonymizer, field: Any) -> Any:  # noqa: ANN401
    """Anonymize the `forValues` of a single filter field."""
    if not isinstance(field, dict):
        return field
    field_name = field.get("fieldInPrimarySource")
    if not isinstance(field_name, str):
        field_name = ""
    field = dict(field)
    if isinstance(rules := field.get("filterRules"), list):
        field["filterRules"] = [
            {
                key: anonymizer.references(field_name, value)
                if key == "forValues"
                else value
                for key, value in rule.items()
            }
            if isinstance(rule, dict)
            else rule
            for rule in rules
        ]
    return field


def anonymize_mapping_file(
    file: PathLike[str],
    locale: LocaleType = DEFAULT_LOCALE,
    seed: SeedType = DEFAULT_SEED,
) -> str:
    """Anonymize a mapping or filter YAML file and return the anonymized YAML string.

    Files whose name ends in `_filter` or `-filter` are treated as filters, all
    others as mappings. YAML comments are always dropped.

    Raises:
        ValueError: If the file name does not start with a stem type or the file
            does not contain a YAML mapping
    """
    file = Path(file)
    stem_type = stem_type_from_path(file)
    raw_mapping = YAML(typ="safe").load(file.read_text(encoding="utf-8"))
    if not isinstance(raw_mapping, dict):
        msg = "file does not contain a YAML mapping"
        raise ValueError(msg)  # noqa: TRY004
    if is_filter_path(file):
        return dump_yaml(anonymize_filter(raw_mapping, stem_type, locale, seed))
    return dump_yaml(anonymize_mapping(raw_mapping, stem_type, locale, seed))


def find_mapping_files(folder: PathLike[str]) -> list[Path]:
    """Return all YAML files in the given folder and its sub-folders, sorted."""
    return sorted(
        file
        for file in Path(folder).rglob("*")
        if file.suffix in {".yaml", ".yml"} and file.is_file()
    )


def write_merged_items(
    items: Iterable[AnyMergedModel],
    count: int = DEFAULT_COUNT,
    out_path: PathLike[str] | None = None,
) -> None:
    """Write the desired number of items from the incoming stream to an NDJSON file."""
    file_path = Path(out_path or Path.cwd()) / "publisher.ndjson"
    with file_path.open("w", encoding="utf-8") as fh:
        for item in track(islice(items, count), total=count, description="working..."):
            line = json.dumps(item, ensure_ascii=False, sort_keys=True, cls=MExEncoder)
            fh.write(f"{line}\n")
