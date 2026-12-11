export type StoryCameraView = 'chase' | 'overview';

export type StoryAction =
	| { type: 'togglePlayback' }
	| { type: 'stepStory'; direction: -1 | 1 }
	| { type: 'scrubTo'; progress: number }
	| { type: 'inspectEvent'; eventId: string }
	| { type: 'setCameraView'; view: StoryCameraView }
	| { type: 'resetStory' }
	| { type: 'toggleCameraMode' };

export interface StoryActionHandlers {
	togglePlayback: () => void;
	stepStory: (direction: -1 | 1) => void;
	scrubTo: (progress: number) => void;
	inspectEvent: (eventId: string) => void;
	setCameraView: (view: StoryCameraView) => void;
	resetStory: () => void;
	toggleCameraMode: () => void;
}

export function dispatchStoryAction(action: StoryAction, handlers: StoryActionHandlers): void {
	switch (action.type) {
		case 'togglePlayback':
			handlers.togglePlayback();
			break;
		case 'stepStory':
			handlers.stepStory(action.direction);
			break;
		case 'scrubTo':
			handlers.scrubTo(action.progress);
			break;
		case 'inspectEvent':
			handlers.inspectEvent(action.eventId);
			break;
		case 'setCameraView':
			handlers.setCameraView(action.view);
			break;
		case 'resetStory':
			handlers.resetStory();
			break;
		case 'toggleCameraMode':
			handlers.toggleCameraMode();
			break;
	}
}
