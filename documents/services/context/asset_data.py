from django.urls import reverse
from urllib.parse import urlencode

from parts.models import Tblpartslist
from .context import BaseDocumentContextBuilder
from .context_action import(
    Action,
    MatchedGroup,
    MatchedItem,
)
from assets.models import (
    Tblmodel,
    Tblassets,
    AssetView,
    JobView
)


def temp_group_params(temp_group_id):
    return urlencode({'temp_group_id': temp_group_id})


def get_gtin_actions(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    gtin = data.get("gtin", {}).get("add_gtin", None)
    items = []

    actions = []
    if gtin:
        actions.append(
            Action(
                label='Add as a Model',
                enabled=True,
                url = f'{reverse("model_information:create_model")}?{query_params}',
                color='warning'
            )
        )

        actions.append(
            Action(
                label='Add as a Part',
                enabled=True,
                url = f'{reverse("parts:create_part")}?{query_params}',
                color='warning'
            )
        )
        items += [ MatchedItem(
            item_type='GTIN',
            title='GTIN not recognised',
            description='',
            obj=None,
            actions=actions
        ) ]
    return items


def get_model(data, temp_group_id=None):
    model_id = data.get("model", {}).get("model_id")
    if model_id:
        model = Tblmodel.objects.filter(pk=model_id).first()
        actions = []
        actions.append(
            Action(
                label='Open',
                enabled=True,
                url=reverse('model_information:model_view', kwargs={'pk': model.pk}),
                color='primary'
            )
        )
        item = MatchedItem(
            item_type='model',
            title=f"{model}",
            description='',
            obj=model,
            actions=actions
        )
        return [item] 
    return []

def get_part(data, temp_group_id=None):
    part_id = data.get("part", {}).get("part_id")
    if part_id:
        part = Tblpartslist.objects.get(pk=part_id)
        actions = []
        actions.append(
            Action(
                label='Open',
                enabled=True,
                url=reverse('parts:part_detail', kwargs={'pk': part.pk}),
                color='primary'
            )
        )
        item = MatchedItem(
            item_type='part',
            title=f"{part}",
            description='',
            obj=part,
            actions=actions
        )
        return [item] 
    return []

def get_models_without_gtin(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)

    model_ids_without_gtin = data.get("model", {}).get("models_without_gtin", {})
    models_without_gtin = Tblmodel.objects.filter(
        pk__in=model_ids_without_gtin,
        gtin__isnull=True,
    )
    items = []
    if models_without_gtin:
        for model in models_without_gtin:
            actions = []
            actions.append(
                Action(
                    label='Open',
                    enabled=True,
                    url=reverse('model_information:model_view', kwargs={'pk': model.pk}),
                    color='outline-secondary'
                )
            )
            actions.append(
                Action(
                    label='Add GTIN',
                    enabled=True,
                    url=f"{reverse('model_information:update_model', kwargs={'pk': model.pk})}?{query_params}",
                    color='warning'
                )
            )
            items += [MatchedItem(
                item_type='Model without GTIN',
                title=f"{model}",
                description='',
                obj=model,
                actions=actions
            )]
    return items 

def get_duplicatable_models(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    duplicatable_models_id = data.get("model", {}).get("duplicatable_models", {})
    items = []
    if duplicatable_models_id:
        duplicatable_models = Tblmodel.objects.filter(
            pk__in=duplicatable_models_id
        )
        for model in duplicatable_models:
            actions = []
            actions.append(
                Action(
                    label='Open',
                    enabled=True,
                    url=reverse('model_information:model_view', kwargs={'pk': model.pk}),
                    color='secondary'
                )
            )
            actions.append(
                Action(
                    label='Copy',
                    enabled=True,
                    url=f"{reverse('model_information:update_model', kwargs={'pk': model.pk})}?{query_params}",
                    color='primary'
                )
            )
            items += [ MatchedItem(
                item_type='Model',
                title=f"{model}",
                description='',
                obj=model,
                actions=actions
            ) ]

    return items


def get_fully_matched_asset(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    asset_id = data.get("asset", {}).get("asset_id")
    prod_date_missing = data.get("asset", {}).get("prod_date_missing")
    items = [] 
    asset = Tblassets.objects.filter(pk=asset_id).first()
    if asset:
        actions = []
        actions.append(
            Action(
                label='Open',
                enabled=True,
                url=f"{reverse("assets:view_asset", kwargs={'pk':asset.pk})}?{query_params}",
                color='primary'
            )
        )
        if prod_date_missing: 
            actions.append(
                Action(
                    label='Update Prod Date',
                    enabled=True,
                    url=f"{reverse("assets:update_asset", kwargs={'pk':asset.pk})}?{query_params}",
                    color='warning'
                )
            )
        items += [ MatchedItem(
            item_type='Asset',
            title=f"{asset}",
            description=f'{asset.modelid}-{asset.serialnumber}',
            obj=asset,
            actions=actions
        ) ]
    return items 

def get_partially_matched_asset(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    items = []

    asset_id = data.get("asset", {}).get("asset_id")
    serial = data.get("asset", {}).get("serialnumber")
    search_text = data.get("search_text")
    asset_ids = data.get("asset", {}).get("assets", [])
    # remove fully matched asset from partially matched list
    asset_ids = [x for x in asset_ids if x != asset_id]
    too_many_assets = data.get("asset", {}).get("too_many_assets", [])


    if asset_ids:
        assets = Tblassets.objects.filter(pk__in=asset_ids)
        for asset in assets:
            actions = []
            actions.append(
                Action(
                    label='Open',
                    enabled=True,
                    url=f"{reverse("assets:view_asset", kwargs={'pk': asset.pk})}?{query_params}",
                    color='outline-secondary'
                )
            )
            actions.append(
                Action(
                    label='Update',
                    enabled=True,
                    url=f"{reverse("assets:update_asset", kwargs={'pk': asset.pk})}?{query_params}",
                    color='warning'
                )
            )
            items += [ MatchedItem(
                item_type='Asset',
                title=f"{asset}",
                description=f'{asset.modelid}-{asset.serialnumber}',
                obj=asset,
                actions=actions
            ) ]

    searches = {}
    if serial:
        searches['serialnumber'] = {
            'name':'Serial Number',
            'url':reverse('assets:assets_list')+f"?serialnumber__icontains={serial or search_text}",
            'count': AssetView.objects.filter(serialnumber__icontains=serial or search_text).count()
        }
    if search_text:
        searches['search_asset_assetid'] = {
            'name':'Assets - Asset No.',
            'url':reverse('assets:assets_list')+f"?assetid__icontains={search_text}",
            'count': AssetView.objects.filter(assetid__icontains=search_text).count()
        }
        searches['search_asset_serialnumber'] = {
            'name':'Assets - SN',
            'url':reverse('assets:assets_list')+f"?serialnumber__icontains={search_text}",
            'count': AssetView.objects.filter(serialnumber__icontains=search_text).count()
        }

        searches['search_job_assetid'] = {
            'name':'Jobs - Asset No.',
            'url':reverse('jobs:jobs_list')+f"?assetid__icontains={search_text}",
            'count': JobView.objects.filter(assetid__pk__icontains=search_text).count()
        }
        searches['search_job_serialnumber'] = {
            'name':'Jobs - SN',
            'url':reverse('jobs:jobs_list')+f"?serialnumber__icontains={search_text}",
            'count': JobView.objects.filter(serialnumber__icontains=search_text).count()
        }
        searches['search_job_jobid'] = {
            'name':'Jobs - Job No.',
            'url':reverse('jobs:jobs_list')+f"?jobid__icontains={search_text}",
            'count': JobView.objects.filter(jobid__icontains=search_text).count()
        }


        actions = []
        for item in searches.values():
            color = 'primary'

            if item['count'] == 0:
                color = 'secondary'

            actions.append(
                Action(
                    label=item['name'],
                    enabled=True,
                    url=item['url'],
                    color=color,
                    count=item['count']
                )
            )
        items += [ MatchedItem(
            item_type='Search',
            title='Assets and Job Searches',
            description='',
            obj=None,
            actions=actions
        ) ]

    return items


def get_create_asset(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    items = []

    asset_data = data.get("asset", {})
    model_id = bool(asset_data.get("model_id"))
    gtin = data.get("gtin", {}).get("add_gtin", None)

    if data.get('model',{}).get('add_model'):
        enabled = False
        description = 'New asset cannot be created. Create a new Model or add GTIN to an existing model.'
    else:
        enabled = True
        description = "Create Asset using the extracted information"
    

    if asset_data.get('create_asset'):

        action = Action(
                label='Create',
                enabled=enabled,
                url=f"{reverse("assets:create_asset")}?{query_params}",
                color='warning'
            )
        items += [ MatchedItem(
            item_type='Asset',
            title="Create Asset",
            description=description,
            obj=None,
            actions=[action]
        ) ]
    return items


class AssetDataContext(
    BaseDocumentContextBuilder
):

    def template_name(self):
       return 'documents/document_processor/asset_data.html' 

    def get_extra_context(self):
        temp_group = self.get_temp_group_id

        exact_match_group = MatchedGroup(
            title='Exact Matches',
            confidence='Full',
            items=[],
            color='success')
        exact_match_group.items += get_fully_matched_asset(
            self.resolved_data,  self.get_temp_group_id
        )
        exact_match_group.items += get_model(
            self.resolved_data,  self.get_temp_group_id
        )
        exact_match_group.items += get_part(
            self.resolved_data,  self.get_temp_group_id
        )

        suggested_actions = MatchedGroup(
            title='Recommended Actions',
            confidence='Full',
            items=[],
            color='primary')
 
        suggested_actions.items += get_create_asset(
                self.resolved_data,  temp_group
        )
        suggested_actions.items += get_gtin_actions(
                    self.resolved_data, temp_group
                )

        partial_matches = MatchedGroup(
            title='Partial Matches',
            confidence='partial',
            items=[],
            color='secondary')

        partial_matches.items += get_partially_matched_asset(
                self.resolved_data,  temp_group
        )

        partial_matches.items += get_models_without_gtin(
                self.resolved_data,  temp_group
        )

        partial_matches.items += get_duplicatable_models(
                self.resolved_data,  temp_group
        )

        

        return {
            'groups': [
                suggested_actions,
                exact_match_group,
                partial_matches,
            ]}


